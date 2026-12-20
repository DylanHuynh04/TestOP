from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol
from uuid import UUID

from app.domain.entities import Article, IngestionJob, IngestionLog, RawArticle
from app.domain.value_objects import Citation, SyncStatus


class ArticleRepository(Protocol):
    def get_by_external_id(self, external_id: int) -> Optional[Article]: ...

    def list_articles(
        self,
        query: Optional[str] = None,
        status: Optional[SyncStatus] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Article], int]: ...

    def upsert_pending(
        self,
        article: Article,
        markdown_content: str,
        new_sha256: str,
    ) -> Article: ...

    def mark_synced(
        self,
        article_id: UUID,
        synced_sha256: str,
        vector_store_id: str,
        openai_file_id: str,
        chunk_count: int,
    ) -> None: ...

    def mark_failed(
        self,
        article_id: UUID,
        error_message: str,
        vector_store_id: Optional[str] = None,
    ) -> None: ...

    def get_active_file_id(self, article_id: UUID) -> Optional[str]: ...


class IngestionJobRepository(Protocol):
    def create(self, job: IngestionJob) -> IngestionJob: ...

    def update(self, job: IngestionJob) -> IngestionJob: ...

    def append_log(self, log: IngestionLog) -> None: ...

    def list_jobs(self, limit: int = 20) -> list[IngestionJob]: ...

    def get_job_with_logs(self, job_id: UUID) -> Optional[tuple[IngestionJob, list[IngestionLog]]]: ...


class ScraperPort(Protocol):
    def fetch_articles(self, max_articles: int = 50) -> list[RawArticle]: ...


class MarkdownConverterPort(Protocol):
    def convert(self, raw: RawArticle) -> str: ...


@dataclass(frozen=True)
class VectorUploadResult:
    vector_store_id: str
    openai_file_id: str
    status: str
    chunk_count: int


class VectorStorePort(Protocol):
    def ensure_vector_store(self) -> str: ...

    def upload_markdown(
        self,
        filename: str,
        content: str,
        attributes: Optional[dict[str, str]] = None,
    ) -> VectorUploadResult: ...

    def delete_file(self, openai_file_id: str) -> None: ...

    def get_status(self) -> dict[str, str]: ...


@dataclass(frozen=True)
class LLMResponse:
    answer: str
    citations: list[Citation]
    model: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: int = 0


class LLMPort(Protocol):
    def answer_question(self, question: str, vector_store_id: str) -> LLMResponse: ...

