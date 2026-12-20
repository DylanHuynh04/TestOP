from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities import Article, IngestionJob, IngestionLog
from app.domain.value_objects import IngestionAction, JobStatus, JobTriggerType, SyncStatus
from app.infrastructure.db.models import (
    ArticleModel,
    ArticleVersionModel,
    IngestionJobModel,
    IngestionLogModel,
    VectorStoreFileModel,
)


def _to_article_entity(model: ArticleModel) -> Article:
    return Article(
        id=model.id,
        external_id=model.external_id,
        slug=model.slug,
        title=model.title,
        source_url=model.source_url,
        locale=model.locale,
        current_sha256=model.current_sha256,
        markdown_path=model.markdown_path,
        source_updated_at=model.source_updated_at,
        sync_status=SyncStatus(model.sync_status),
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_job_entity(model: IngestionJobModel) -> IngestionJob:
    return IngestionJob(
        id=model.id,
        trigger_type=JobTriggerType(model.trigger_type),
        status=JobStatus(model.status),
        added_count=model.added_count,
        updated_count=model.updated_count,
        skipped_count=model.skipped_count,
        failed_count=model.failed_count,
        total_chunks_embedded=model.total_chunks_embedded,
        error_summary=model.error_summary,
        started_at=model.started_at,
        finished_at=model.finished_at,
    )


def _to_log_entity(model: IngestionLogModel) -> IngestionLog:
    return IngestionLog(
        id=model.id,
        job_id=model.job_id,
        article_id=model.article_id,
        action=IngestionAction(model.action),
        message=model.message,
        metadata=model.metadata_json or {},
        created_at=model.created_at,
    )


class SqlAlchemyArticleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_by_external_id(self, external_id: int) -> Optional[Article]:
        with self._session_factory() as session:
            stmt = select(ArticleModel).where(ArticleModel.external_id == external_id)
            model = session.scalar(stmt)
            return _to_article_entity(model) if model else None

    def list_articles(
        self,
        query: Optional[str] = None,
        status: Optional[SyncStatus] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Article], int]:
        with self._session_factory() as session:
            filters = []
            if query:
                pattern = f"%{query.strip()}%"
                filters.append(or_(ArticleModel.title.ilike(pattern), ArticleModel.slug.ilike(pattern)))
            if status:
                filters.append(ArticleModel.sync_status == status.value)

            count_stmt = select(func.count(ArticleModel.id)).where(*filters)
            total = int(session.scalar(count_stmt) or 0)

            offset = max(page - 1, 0) * page_size
            items_stmt = (
                select(ArticleModel)
                .where(*filters)
                .order_by(ArticleModel.updated_at.desc())
                .offset(offset)
                .limit(page_size)
            )
            models = session.scalars(items_stmt).all()
            return [_to_article_entity(m) for m in models], total

    def upsert_pending(
        self,
        article: Article,
        markdown_content: str,
        new_sha256: str,
    ) -> Article:
        with self._session_factory() as session:
            stmt = select(ArticleModel).where(ArticleModel.external_id == article.external_id)
            model = session.scalar(stmt)

            if model is None:
                model = ArticleModel(
                    id=article.id,
                    external_id=article.external_id,
                    slug=article.slug,
                    title=article.title,
                    source_url=article.source_url,
                    locale=article.locale,
                    current_sha256=article.current_sha256,
                    markdown_path=article.markdown_path,
                    source_updated_at=article.source_updated_at,
                    sync_status=SyncStatus.PENDING.value,
                )
                session.add(model)
                session.flush()
                next_version = 1
            else:
                model.title = article.title
                model.slug = article.slug
                model.source_url = article.source_url
                model.markdown_path = article.markdown_path
                model.source_updated_at = article.source_updated_at
                model.sync_status = SyncStatus.PENDING.value
                max_ver = session.scalar(
                    select(func.max(ArticleVersionModel.version_number)).where(
                        ArticleVersionModel.article_id == model.id
                    )
                )
                next_version = int(max_ver or 0) + 1

            version = ArticleVersionModel(
                id=uuid4(),
                article_id=model.id,
                version_number=next_version,
                sha256=new_sha256,
                markdown_content=markdown_content,
            )
            session.add(version)
            session.commit()
            session.refresh(model)
            return _to_article_entity(model)

    def mark_synced(
        self,
        article_id: UUID,
        synced_sha256: str,
        vector_store_id: str,
        openai_file_id: str,
        chunk_count: int,
    ) -> None:
        now = datetime.now(timezone.utc)
        with self._session_factory() as session:
            article = session.get(ArticleModel, article_id)
            if article is not None:
                article.current_sha256 = synced_sha256
                article.sync_status = SyncStatus.SYNCED.value
                article.updated_at = now

            vs_file = session.scalar(
                select(VectorStoreFileModel).where(VectorStoreFileModel.article_id == article_id)
            )
            if vs_file is None:
                vs_file = VectorStoreFileModel(
                    id=uuid4(),
                    article_id=article_id,
                    vector_store_id=vector_store_id,
                    openai_file_id=openai_file_id,
                    uploaded_sha256=synced_sha256,
                    chunk_count=chunk_count,
                    status="COMPLETED",
                    last_error=None,
                    synced_at=now,
                )
                session.add(vs_file)
            else:
                vs_file.vector_store_id = vector_store_id
                vs_file.openai_file_id = openai_file_id
                vs_file.uploaded_sha256 = synced_sha256
                vs_file.chunk_count = chunk_count
                vs_file.status = "COMPLETED"
                vs_file.last_error = None
                vs_file.synced_at = now

            session.commit()

    def mark_failed(
        self,
        article_id: UUID,
        error_message: str,
        vector_store_id: Optional[str] = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        with self._session_factory() as session:
            article = session.get(ArticleModel, article_id)
            if article is not None:
                article.sync_status = SyncStatus.FAILED.value
                article.updated_at = now

            vs_file = session.scalar(
                select(VectorStoreFileModel).where(VectorStoreFileModel.article_id == article_id)
            )
            if vs_file is None:
                vs_file = VectorStoreFileModel(
                    id=uuid4(),
                    article_id=article_id,
                    vector_store_id=vector_store_id or "unknown",
                    openai_file_id=None,
                    uploaded_sha256=None,
                    chunk_count=0,
                    status="FAILED",
                    last_error=error_message,
                )
                session.add(vs_file)
            else:
                vs_file.status = "FAILED"
                vs_file.last_error = error_message

            session.commit()

    def get_active_file_id(self, article_id: UUID) -> Optional[str]:
        with self._session_factory() as session:
            stmt = select(VectorStoreFileModel.openai_file_id).where(
                VectorStoreFileModel.article_id == article_id
            )
            return session.scalar(stmt)


class SqlAlchemyIngestionJobRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create(self, job: IngestionJob) -> IngestionJob:
        with self._session_factory() as session:
            model = IngestionJobModel(
                id=job.id,
                trigger_type=job.trigger_type.value,
                status=job.status.value,
                added_count=job.added_count,
                updated_count=job.updated_count,
                skipped_count=job.skipped_count,
                failed_count=job.failed_count,
                total_chunks_embedded=job.total_chunks_embedded,
                error_summary=job.error_summary,
                started_at=job.started_at,
                finished_at=job.finished_at,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_job_entity(model)

    def update(self, job: IngestionJob) -> IngestionJob:
        with self._session_factory() as session:
            model = session.get(IngestionJobModel, job.id)
            if model is not None:
                model.status = job.status.value
                model.added_count = job.added_count
                model.updated_count = job.updated_count
                model.skipped_count = job.skipped_count
                model.failed_count = job.failed_count
                model.total_chunks_embedded = job.total_chunks_embedded
                model.error_summary = job.error_summary
                model.finished_at = job.finished_at
                session.commit()
                session.refresh(model)
                return _to_job_entity(model)
            return job

    def append_log(self, log: IngestionLog) -> None:
        with self._session_factory() as session:
            model = IngestionLogModel(
                id=log.id,
                job_id=log.job_id,
                article_id=log.article_id,
                action=log.action.value,
                message=log.message,
                metadata_json=log.metadata,
                created_at=log.created_at,
            )
            session.add(model)
            session.commit()

    def list_jobs(self, limit: int = 20) -> list[IngestionJob]:
        with self._session_factory() as session:
            stmt = (
                select(IngestionJobModel)
                .order_by(IngestionJobModel.started_at.desc())
                .limit(limit)
            )
            models = session.scalars(stmt).all()
            return [_to_job_entity(m) for m in models]

    def get_job_with_logs(
        self, job_id: UUID
    ) -> Optional[tuple[IngestionJob, list[IngestionLog]]]:
        with self._session_factory() as session:
            job_model = session.get(IngestionJobModel, job_id)
            if job_model is None:
                return None
            logs_stmt = (
                select(IngestionLogModel)
                .where(IngestionLogModel.job_id == job_id)
                .order_by(IngestionLogModel.created_at.asc())
            )
            log_models = session.scalars(logs_stmt).all()
            return _to_job_entity(job_model), [_to_log_entity(l) for l in log_models]

