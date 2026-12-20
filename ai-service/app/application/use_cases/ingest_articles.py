from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.application.ports import (
    ArticleRepository,
    IngestionJobRepository,
    MarkdownConverterPort,
    ScraperPort,
    VectorStorePort,
)
from app.domain.entities import Article, IngestionJob, IngestionLog
from app.domain.exceptions import EmptyArticleBodyError
from app.domain.value_objects import ContentHash, IngestionAction, JobTriggerType, SyncStatus
from app.infrastructure.logging import get_logger

logger = get_logger(__name__)


class IngestArticlesUseCase:
    """Idempotent ingestion pipeline with SHA-256 delta detection and safe Vector Store sync."""

    def __init__(
        self,
        scraper: ScraperPort,
        converter: MarkdownConverterPort,
        article_repo: ArticleRepository,
        job_repo: IngestionJobRepository,
        vector_store: Optional[VectorStorePort] = None,
        output_dir: str = "./data/articles",
    ) -> None:
        self._scraper = scraper
        self._converter = converter
        self._article_repo = article_repo
        self._job_repo = job_repo
        self._vector_store = vector_store
        self._output_dir = Path(output_dir)

    def execute(
        self,
        trigger_type: JobTriggerType = JobTriggerType.CLI,
        max_articles: int = 50,
    ) -> IngestionJob:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        job = self._job_repo.create(IngestionJob(trigger_type=trigger_type))

        vector_store_id: Optional[str] = None
        try:
            if self._vector_store is not None:
                vector_store_id = self._vector_store.ensure_vector_store()

            raw_articles = self._scraper.fetch_articles(max_articles=max_articles)
        except Exception as exc:
            job.finalize(fatal_error=str(exc))
            self._job_repo.update(job)
            logger.error(
                "Ingestion job failed fatally",
                extra={"extra_fields": {"job_id": str(job.id), "error": str(exc)}},
            )
            return job

        for raw in raw_articles:
            try:
                markdown = self._converter.convert(raw)
            except EmptyArticleBodyError as exc:
                job.record(IngestionAction.SKIPPED)
                self._job_repo.append_log(
                    IngestionLog(
                        job_id=job.id,
                        action=IngestionAction.SKIPPED,
                        message=exc.message,
                        metadata={"external_id": raw.external_id, "slug": raw.slug},
                    )
                )
                continue

            new_hash = ContentHash.from_text(markdown)
            md_path = self._output_dir / f"{raw.slug}.md"
            md_path.write_text(markdown, encoding="utf-8")

            existing = self._article_repo.get_by_external_id(raw.external_id)
            if existing is not None:
                unchanged = not existing.has_content_changed(new_hash)
                if unchanged and existing.sync_status == SyncStatus.SYNCED:
                    job.record(IngestionAction.SKIPPED)
                    self._job_repo.append_log(
                        IngestionLog(
                            job_id=job.id,
                            article_id=existing.id,
                            action=IngestionAction.SKIPPED,
                            message=f"Unchanged article skipped: {raw.slug}",
                            metadata={"sha256": new_hash.value},
                        )
                    )
                    continue
                action = IngestionAction.UPDATED
                article = existing
                article.title = raw.title
                article.slug = raw.slug
                article.source_url = raw.source_url
                article.markdown_path = str(md_path)
                article.source_updated_at = raw.source_updated_at
            else:
                action = IngestionAction.ADDED
                article = Article(
                    external_id=raw.external_id,
                    slug=raw.slug,
                    title=raw.title,
                    source_url=raw.source_url,
                    locale=raw.locale,
                    current_sha256=new_hash.value,
                    markdown_path=str(md_path),
                    source_updated_at=raw.source_updated_at,
                    sync_status=SyncStatus.PENDING,
                )

            persisted = self._article_repo.upsert_pending(
                article=article,
                markdown_content=markdown,
                new_sha256=new_hash.value,
            )

            # Scrape-only mode (no vector store attached yet)
            if self._vector_store is None:
                job.record(action, chunks=0)
                self._job_repo.append_log(
                    IngestionLog(
                        job_id=job.id,
                        article_id=persisted.id,
                        action=action,
                        message=f"Saved markdown ({action.value}, no vector store): {raw.slug}",
                        metadata={"sha256": new_hash.value, "path": str(md_path)},
                    )
                )
                continue

            # Two-phase safe Vector Store upload (outside DB transaction)
            try:
                old_file_id = self._article_repo.get_active_file_id(persisted.id)
                result = self._vector_store.upload_markdown(
                    filename=f"{raw.slug}.md",
                    content=markdown,
                    attributes={
                        "external_id": str(raw.external_id),
                        "slug": raw.slug,
                        "source_url": raw.source_url,
                    },
                )
                if result.status != "completed":
                    raise RuntimeError(f"Vector store indexing status was {result.status!r}")

                self._article_repo.mark_synced(
                    article_id=persisted.id,
                    synced_sha256=new_hash.value,
                    vector_store_id=result.vector_store_id,
                    openai_file_id=result.openai_file_id,
                    chunk_count=result.chunk_count,
                )

                # Remove superseded file only after replacement succeeds
                if old_file_id and old_file_id != result.openai_file_id:
                    try:
                        self._vector_store.delete_file(old_file_id)
                    except Exception as cleanup_exc:
                        logger.warning(
                            "Failed to delete old OpenAI file after replacement",
                            extra={
                                "extra_fields": {
                                    "old_file_id": old_file_id,
                                    "error": str(cleanup_exc),
                                }
                            },
                        )

                job.record(action, chunks=result.chunk_count)
                self._job_repo.append_log(
                    IngestionLog(
                        job_id=job.id,
                        article_id=persisted.id,
                        action=action,
                        message=f"{action.value} & indexed {raw.slug} ({result.chunk_count} chunks)",
                        metadata={
                            "sha256": new_hash.value,
                            "openai_file_id": result.openai_file_id,
                            "chunks": result.chunk_count,
                        },
                    )
                )
            except Exception as exc:
                self._article_repo.mark_failed(
                    article_id=persisted.id,
                    error_message=str(exc),
                    vector_store_id=vector_store_id,
                )
                job.record(IngestionAction.FAILED)
                self._job_repo.append_log(
                    IngestionLog(
                        job_id=job.id,
                        article_id=persisted.id,
                        action=IngestionAction.FAILED,
                        message=f"Failed to index {raw.slug}: {exc}",
                        metadata={"sha256": new_hash.value},
                    )
                )

        job.finalize()
        self._job_repo.update(job)
        logger.info(
            "Ingestion job finished",
            extra={
                "extra_fields": {
                    "job_id": str(job.id),
                    "status": job.status.value,
                    "added": job.added_count,
                    "updated": job.updated_count,
                    "skipped": job.skipped_count,
                    "failed": job.failed_count,
                    "chunks_embedded": job.total_chunks_embedded,
                }
            },
        )
        return job

