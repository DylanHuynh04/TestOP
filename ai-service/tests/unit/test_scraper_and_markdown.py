from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from uuid import UUID

import httpx
import pytest

from app.application.ports import VectorUploadResult
from app.application.use_cases.ingest_articles import IngestArticlesUseCase
from app.domain.entities import Article, IngestionJob, IngestionLog, RawArticle
from app.domain.exceptions import EmptyArticleBodyError
from app.domain.value_objects import JobStatus, JobTriggerType, SyncStatus
from app.infrastructure.markdown.converter import BeautifulSoupMarkdownConverter
from app.infrastructure.zendesk.scraper import ZendeskScraperAdapter


class InMemoryArticleRepo:
    def __init__(self) -> None:
        self.by_ext: dict[int, Article] = {}
        self.file_ids: dict[UUID, str] = {}

    def get_by_external_id(self, external_id: int) -> Optional[Article]:
        return self.by_ext.get(external_id)

    def list_articles(self, query=None, status=None, page=1, page_size=20):
        items = list(self.by_ext.values())
        return items, len(items)

    def upsert_pending(self, article: Article, markdown_content: str, new_sha256: str) -> Article:
        article.sync_status = SyncStatus.PENDING
        self.by_ext[article.external_id] = article
        return article

    def mark_synced(
        self,
        article_id: UUID,
        synced_sha256: str,
        vector_store_id: str,
        openai_file_id: str,
        chunk_count: int,
    ) -> None:
        for art in self.by_ext.values():
            if art.id == article_id:
                art.current_sha256 = synced_sha256
                art.sync_status = SyncStatus.SYNCED
                self.file_ids[article_id] = openai_file_id

    def mark_failed(
        self,
        article_id: UUID,
        error_message: str,
        vector_store_id: Optional[str] = None,
    ) -> None:
        for art in self.by_ext.values():
            if art.id == article_id:
                art.sync_status = SyncStatus.FAILED

    def get_active_file_id(self, article_id: UUID) -> Optional[str]:
        return self.file_ids.get(article_id)


class InMemoryJobRepo:
    def __init__(self) -> None:
        self.jobs: list[IngestionJob] = []
        self.logs: list[IngestionLog] = []

    def create(self, job: IngestionJob) -> IngestionJob:
        self.jobs.append(job)
        return job

    def update(self, job: IngestionJob) -> IngestionJob:
        return job

    def append_log(self, log: IngestionLog) -> None:
        self.logs.append(log)

    def list_jobs(self, limit: int = 20):
        return self.jobs[:limit]

    def get_job_with_logs(self, job_id: UUID):
        return None


class FakeScraper:
    def __init__(self, articles: list[RawArticle]) -> None:
        self._articles = articles

    def fetch_articles(self, max_articles: int = 50) -> list[RawArticle]:
        return self._articles[:max_articles]


class FakeVectorStore:
    def __init__(self, fail_on_slug: Optional[str] = None) -> None:
        self.fail_on_slug = fail_on_slug
        self.uploaded: list[str] = []
        self.deleted: list[str] = []
        self._counter = 0

    def ensure_vector_store(self) -> str:
        return "vs_test_123"

    def upload_markdown(self, filename: str, content: str, attributes=None) -> VectorUploadResult:
        if self.fail_on_slug and self.fail_on_slug in filename:
            raise RuntimeError("Simulated OpenAI 500 error")
        self._counter += 1
        file_id = f"file_{self._counter}"
        self.uploaded.append(filename)
        return VectorUploadResult(
            vector_store_id="vs_test_123",
            openai_file_id=file_id,
            status="completed",
            chunk_count=3,
        )

    def delete_file(self, openai_file_id: str) -> None:
        self.deleted.append(openai_file_id)

    def get_status(self) -> dict[str, str]:
        return {"id": "vs_test_123", "status": "completed"}


def test_markdown_converter_cleans_noise_and_preserves_structure() -> None:
    raw = RawArticle(
        external_id=42,
        title="How to Add a YouTube Video",
        slug="how-to-add-a-youtube-video-42",
        source_url="https://support.optisigns.com/hc/en-us/articles/42",
        body_html="""
        <nav>Top Nav Menu</nav>
        <div class="advertisement">Buy now!</div>
        <script>alert('xss')</script>
        <!-- hidden comment -->
        <h2>Steps</h2>
        <p>Open the <a href="/hc/en-us/articles/99">Files/Assets page</a>.</p>
        <pre><code class="language-bash">echo "hello"</code></pre>
        <footer>Footer links</footer>
        """,
    )
    md = BeautifulSoupMarkdownConverter().convert(raw)

    assert "# How to Add a YouTube Video" in md
    assert "Article URL: https://support.optisigns.com/hc/en-us/articles/42" in md
    assert "## Steps" in md
    assert "[Files/Assets page](/hc/en-us/articles/99)" in md
    assert "```bash" in md
    assert 'echo "hello"' in md
    assert "Top Nav Menu" not in md
    assert "Buy now!" not in md
    assert "alert(" not in md
    assert "Footer links" not in md


def test_markdown_converter_raises_on_empty_body() -> None:
    raw = RawArticle(
        external_id=9,
        title="Empty",
        slug="empty-9",
        source_url="https://support.optisigns.com/hc/en-us/articles/9",
        body_html="   <script>noop()</script>  ",
    )
    with pytest.raises(EmptyArticleBodyError):
        BeautifulSoupMarkdownConverter().convert(raw)


def test_zendesk_scraper_handles_pagination_and_deduplicates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "page=2" in str(request.url):
            return httpx.Response(
                200,
                content=json.dumps(
                    {
                        "articles": [
                            {"id": 1, "title": "Duplicate", "body": "<p>Dup</p>", "html_url": "https://example.com/1"},
                            {"id": 2, "title": "Second", "body": "<p>Two</p>", "html_url": "https://example.com/2"},
                            {"id": 3, "title": "Draft", "body": "<p>Skip</p>", "draft": True},
                        ],
                        "next_page": None,
                    }
                ),
            )
        return httpx.Response(
            200,
            content=json.dumps(
                {
                    "articles": [
                        {"id": 1, "title": "First", "body": "<p>One</p>", "html_url": "https://example.com/1"}
                    ],
                    "next_page": "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?page=2",
                }
            ),
        )

    scraper = ZendeskScraperAdapter(transport=httpx.MockTransport(handler))
    articles = scraper.fetch_articles(max_articles=10)
    assert [a.external_id for a in articles] == [1, 2]


def test_ingest_use_case_delta_sync_and_failure_safety(tmp_path: Path) -> None:
    art_repo = InMemoryArticleRepo()
    job_repo = InMemoryJobRepo()
    vs = FakeVectorStore()

    v1 = RawArticle(
        external_id=100,
        title="YouTube Guide",
        slug="youtube-guide-100",
        source_url="https://support.optisigns.com/hc/en-us/articles/100",
        body_html="<p>Step 1</p>",
    )
    empty = RawArticle(
        external_id=101,
        title="Empty Guide",
        slug="empty-guide-101",
        source_url="https://support.optisigns.com/hc/en-us/articles/101",
        body_html="",
    )

    # Run 1: adds v1, skips empty
    uc = IngestArticlesUseCase(
        scraper=FakeScraper([v1, empty]),
        converter=BeautifulSoupMarkdownConverter(),
        article_repo=art_repo,
        job_repo=job_repo,
        vector_store=vs,
        output_dir=str(tmp_path),
    )
    job1 = uc.execute(trigger_type=JobTriggerType.CLI)
    assert job1.status == JobStatus.COMPLETED
    assert job1.added_count == 1
    assert job1.skipped_count == 1
    assert job1.total_chunks_embedded == 3
    assert (tmp_path / "youtube-guide-100.md").exists()

    # Run 2: unchanged v1 is skipped
    job2 = uc.execute(trigger_type=JobTriggerType.CRON)
    assert job2.added_count == 0
    assert job2.updated_count == 0
    assert job2.skipped_count == 2

    # Run 3: updated v1 uploads new file and deletes old file
    v2 = RawArticle(
        external_id=100,
        title="YouTube Guide",
        slug="youtube-guide-100",
        source_url="https://support.optisigns.com/hc/en-us/articles/100",
        body_html="<p>Step 1 and Step 2</p>",
    )
    uc_v2 = IngestArticlesUseCase(
        scraper=FakeScraper([v2]),
        converter=BeautifulSoupMarkdownConverter(),
        article_repo=art_repo,
        job_repo=job_repo,
        vector_store=vs,
        output_dir=str(tmp_path),
    )
    job3 = uc_v2.execute(trigger_type=JobTriggerType.CRON)
    assert job3.updated_count == 1
    assert vs.deleted == ["file_1"]

    # Run 4: failed upload leaves article FAILED (never SYNCED)
    v3 = RawArticle(
        external_id=100,
        title="YouTube Guide",
        slug="youtube-guide-100",
        source_url="https://support.optisigns.com/hc/en-us/articles/100",
        body_html="<p>Step 1, Step 2, Step 3</p>",
    )
    uc_fail = IngestArticlesUseCase(
        scraper=FakeScraper([v3]),
        converter=BeautifulSoupMarkdownConverter(),
        article_repo=art_repo,
        job_repo=job_repo,
        vector_store=FakeVectorStore(fail_on_slug="youtube-guide"),
        output_dir=str(tmp_path),
    )
    job4 = uc_fail.execute(trigger_type=JobTriggerType.CRON)
    assert job4.status == JobStatus.PARTIAL_FAILED
    assert job4.failed_count == 1
    assert art_repo.get_by_external_id(100).sync_status == SyncStatus.FAILED  # type: ignore[union-attr]

