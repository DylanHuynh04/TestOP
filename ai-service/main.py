from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

# Ensure `ai-service/` is importable when invoked as `python ai-service/main.py` or in root Docker
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from app.application.use_cases.ingest_articles import IngestArticlesUseCase
from app.domain.entities import Article, IngestionJob, IngestionLog
from app.domain.value_objects import JobStatus, JobTriggerType, SyncStatus
from app.infrastructure.config import get_settings
from app.infrastructure.logging import configure_logging, get_logger
from app.infrastructure.markdown.converter import BeautifulSoupMarkdownConverter
from app.infrastructure.provider_factory import build_vector_store, resolve_active_provider
from app.infrastructure.zendesk.scraper import ZendeskScraperAdapter

logger = get_logger("daily_sync")


class JsonFileArticleRepository:
    """Lightweight state store enabling `docker run -e API_KEY=...` without PostgreSQL."""

    def __init__(self, state_path: Path) -> None:
        self._state_path = state_path
        self._records: dict[int, dict] = {}
        self._load()

    def _load(self) -> None:
        if not self._state_path.exists():
            return
        try:
            raw = json.loads(self._state_path.read_text(encoding="utf-8"))
            self._records = {int(k): v for k, v in raw.items()}
        except Exception:
            self._records = {}

    def _save(self) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = {str(k): v for k, v in self._records.items()}
        self._state_path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")

    def get_by_external_id(self, external_id: int) -> Optional[Article]:
        rec = self._records.get(external_id)
        if not rec:
            return None
        return Article(
            id=UUID(rec["id"]),
            external_id=int(external_id),
            slug=rec["slug"],
            title=rec["title"],
            source_url=rec["source_url"],
            current_sha256=rec["sha256"],
            markdown_path=rec.get("markdown_path"),
            sync_status=SyncStatus(rec.get("sync_status", "PENDING")),
        )

    def list_articles(self, query=None, status=None, page=1, page_size=20):
        return [], 0

    def upsert_pending(self, article: Article, markdown_content: str, new_sha256: str) -> Article:
        self._records[article.external_id] = {
            "id": str(article.id),
            "slug": article.slug,
            "title": article.title,
            "source_url": article.source_url,
            "sha256": new_sha256,
            "markdown_path": article.markdown_path,
            "sync_status": SyncStatus.PENDING.value,
            "openai_file_id": self._records.get(article.external_id, {}).get("openai_file_id"),
        }
        self._save()
        return article

    def mark_synced(
        self,
        article_id: UUID,
        synced_sha256: str,
        vector_store_id: str,
        openai_file_id: str,
        chunk_count: int,
    ) -> None:
        for rec in self._records.values():
            if rec["id"] == str(article_id):
                rec["sha256"] = synced_sha256
                rec["sync_status"] = SyncStatus.SYNCED.value
                rec["vector_store_id"] = vector_store_id
                rec["openai_file_id"] = openai_file_id
                rec["chunk_count"] = chunk_count
                break
        self._save()

    def mark_failed(
        self,
        article_id: UUID,
        error_message: str,
        vector_store_id: Optional[str] = None,
    ) -> None:
        for rec in self._records.values():
            if rec["id"] == str(article_id):
                rec["sync_status"] = SyncStatus.FAILED.value
                rec["last_error"] = error_message
                break
        self._save()

    def get_active_file_id(self, article_id: UUID) -> Optional[str]:
        for rec in self._records.values():
            if rec["id"] == str(article_id):
                return rec.get("openai_file_id")
        return None


class StdoutJobRepository:
    """Minimal job repository for standalone CLI mode."""

    def create(self, job: IngestionJob) -> IngestionJob:
        return job

    def update(self, job: IngestionJob) -> IngestionJob:
        return job

    def append_log(self, log: IngestionLog) -> None:
        logger.info(
            log.message,
            extra={"extra_fields": {"action": log.action.value, **log.metadata}},
        )

    def list_jobs(self, limit: int = 20):
        return []

    def get_job_with_logs(self, job_id: UUID):
        return None


def main() -> int:
    settings = get_settings()
    configure_logging(settings.log_level)

    trigger_raw = os.getenv("INGESTION_TRIGGER", "CLI").upper()
    trigger_type = (
        JobTriggerType(trigger_raw)
        if trigger_raw in {t.value for t in JobTriggerType}
        else JobTriggerType.CLI
    )

    use_postgres = bool(os.getenv("DATABASE_URL"))
    if use_postgres:
        from app.infrastructure.db.repositories import (
            SqlAlchemyArticleRepository,
            SqlAlchemyIngestionJobRepository,
        )
        from app.infrastructure.db.session import get_session_factory

        session_factory = get_session_factory()
        article_repo = SqlAlchemyArticleRepository(session_factory)
        job_repo = SqlAlchemyIngestionJobRepository(session_factory)
        mode = "postgres"
    else:
        state_file = Path(settings.articles_output_dir) / ".sync_state.json"
        article_repo = JsonFileArticleRepository(state_file)
        job_repo = StdoutJobRepository()
        mode = "local-json"

    # Support API_KEY (take-home rubric), GEMINI_API_KEY, and OPENAI_API_KEY
    env_api_key = (os.getenv("API_KEY") or "").strip()
    vector_store = build_vector_store(settings, override_api_key=env_api_key)
    active_provider = resolve_active_provider(settings)

    if vector_store is None:
        logger.warning(
            "No GEMINI_API_KEY / OPENAI_API_KEY / API_KEY provided; running in scrape-only Markdown mode."
        )

    extra_queries = [q.strip() for q in settings.zendesk_extra_queries.split(",") if q.strip()]
    use_case = IngestArticlesUseCase(
        scraper=ZendeskScraperAdapter(
            base_url=settings.zendesk_base_url,
            locale=settings.zendesk_locale,
            timeout_seconds=settings.scraper_timeout_seconds,
            extra_queries=extra_queries,
        ),
        converter=BeautifulSoupMarkdownConverter(),
        article_repo=article_repo,
        job_repo=job_repo,
        vector_store=vector_store,
        output_dir=settings.articles_output_dir,
    )

    job = use_case.execute(
        trigger_type=trigger_type,
        max_articles=settings.zendesk_max_articles,
    )

    summary = {
        "mode": mode,
        "provider": active_provider,
        "status": job.status.value,
        "added": job.added_count,
        "updated": job.updated_count,
        "skipped": job.skipped_count,
        "failed": job.failed_count,
        "chunks_embedded": job.total_chunks_embedded,
        "vector_store_id": vector_store.vector_store_id if vector_store else None,
        "error_summary": job.error_summary,
    }
    if not use_postgres:
        jobs_file = Path(settings.articles_output_dir) / ".sync_jobs.json"
        existing_jobs: list[dict] = []
        if jobs_file.exists():
            try:
                existing_jobs = json.loads(jobs_file.read_text(encoding="utf-8"))
            except Exception:
                existing_jobs = []
        existing_jobs.insert(
            0,
            {
                "id": str(job.id),
                "triggerType": job.trigger_type.value,
                "status": job.status.value,
                "addedCount": job.added_count,
                "updatedCount": job.updated_count,
                "skippedCount": job.skipped_count,
                "failedCount": job.failed_count,
                "totalChunksEmbedded": job.total_chunks_embedded,
                "errorSummary": job.error_summary,
                "startedAt": job.started_at.isoformat(),
                "finishedAt": job.finished_at.isoformat() if job.finished_at else None,
            },
        )
        jobs_file.write_text(json.dumps(existing_jobs[:20], indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))

    if job.status == JobStatus.FAILED:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

