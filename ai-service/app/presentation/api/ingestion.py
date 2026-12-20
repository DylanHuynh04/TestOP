from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status

from app.application.use_cases.ingest_articles import IngestArticlesUseCase
from app.domain.value_objects import JobTriggerType
from app.infrastructure.config import Settings, get_settings
from app.infrastructure.db.repositories import (
    SqlAlchemyArticleRepository,
    SqlAlchemyIngestionJobRepository,
)
from app.infrastructure.db.session import get_session_factory
from app.infrastructure.markdown.converter import BeautifulSoupMarkdownConverter
from app.infrastructure.provider_factory import build_vector_store
from app.infrastructure.zendesk.scraper import ZendeskScraperAdapter
from app.presentation.dependencies import verify_service_token

router = APIRouter(prefix="/ingestion", tags=["ingestion"], dependencies=[Depends(verify_service_token)])


def _serialize_job(job) -> dict[str, object]:
    return {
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
    }


@router.get("/jobs")
def list_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    try:
        repo = SqlAlchemyIngestionJobRepository(get_session_factory())
        jobs = repo.list_jobs(limit=limit)
        return {"items": [_serialize_job(j) for j in jobs]}
    except Exception:
        import json
        from pathlib import Path

        jobs_file = Path(settings.articles_output_dir) / ".sync_jobs.json"
        if jobs_file.exists():
            try:
                items = json.loads(jobs_file.read_text(encoding="utf-8"))
                return {"items": items[:limit]}
            except Exception:
                pass
        return {"items": []}


@router.get("/jobs/{job_id}")
def get_job(job_id: UUID) -> dict[str, object]:
    repo = SqlAlchemyIngestionJobRepository(get_session_factory())
    found = repo.get_job_with_logs(job_id)
    if found is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "JOB_NOT_FOUND", "message": f"Job {job_id} not found."}},
        )
    job, logs = found
    return {
        "job": _serialize_job(job),
        "logs": [
            {
                "id": str(log.id),
                "articleId": str(log.article_id) if log.article_id else None,
                "action": log.action.value,
                "message": log.message,
                "metadata": log.metadata,
                "createdAt": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }


def _run_ingestion_job(settings: Settings) -> None:
    session_factory = get_session_factory()
    vector_store = build_vector_store(settings)
    extra_queries = [q.strip() for q in settings.zendesk_extra_queries.split(",") if q.strip()]
    use_case = IngestArticlesUseCase(
        scraper=ZendeskScraperAdapter(
            base_url=settings.zendesk_base_url,
            locale=settings.zendesk_locale,
            timeout_seconds=settings.scraper_timeout_seconds,
            extra_queries=extra_queries,
        ),
        converter=BeautifulSoupMarkdownConverter(),
        article_repo=SqlAlchemyArticleRepository(session_factory),
        job_repo=SqlAlchemyIngestionJobRepository(session_factory),
        vector_store=vector_store,
        output_dir=settings.articles_output_dir,
    )
    use_case.execute(
        trigger_type=JobTriggerType.MANUAL,
        max_articles=settings.zendesk_max_articles,
    )


@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
def trigger_ingestion(
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    background_tasks.add_task(_run_ingestion_job, settings)
    return {"status": "QUEUED", "message": "Ingestion job scheduled in background."}

