from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from app.domain.value_objects import (
    ContentHash,
    IngestionAction,
    JobStatus,
    JobTriggerType,
    SyncStatus,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class RawArticle:
    """Unprocessed article fetched from an external help center source."""

    external_id: int
    title: str
    slug: str
    source_url: str
    body_html: str
    locale: str = "en-us"
    source_updated_at: Optional[datetime] = None


@dataclass
class Article:
    """Core domain entity representing a knowledge base article."""

    external_id: int
    slug: str
    title: str
    source_url: str
    current_sha256: str
    locale: str = "en-us"
    markdown_path: Optional[str] = None
    source_updated_at: Optional[datetime] = None
    sync_status: SyncStatus = SyncStatus.PENDING
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def has_content_changed(self, new_hash: ContentHash) -> bool:
        return not new_hash.matches(self.current_sha256)

    def mark_synced(self, synced_hash: ContentHash) -> None:
        self.current_sha256 = synced_hash.value
        self.sync_status = SyncStatus.SYNCED
        self.updated_at = utc_now()

    def mark_failed(self) -> None:
        self.sync_status = SyncStatus.FAILED
        self.updated_at = utc_now()


@dataclass
class IngestionJob:
    trigger_type: JobTriggerType
    status: JobStatus = JobStatus.RUNNING
    added_count: int = 0
    updated_count: int = 0
    skipped_count: int = 0
    failed_count: int = 0
    total_chunks_embedded: int = 0
    error_summary: Optional[str] = None
    id: UUID = field(default_factory=uuid4)
    started_at: datetime = field(default_factory=utc_now)
    finished_at: Optional[datetime] = None

    def record(self, action: IngestionAction, chunks: int = 0) -> None:
        if action == IngestionAction.ADDED:
            self.added_count += 1
            self.total_chunks_embedded += chunks
        elif action == IngestionAction.UPDATED:
            self.updated_count += 1
            self.total_chunks_embedded += chunks
        elif action == IngestionAction.SKIPPED:
            self.skipped_count += 1
        elif action == IngestionAction.FAILED:
            self.failed_count += 1

    def finalize(self, fatal_error: Optional[str] = None) -> None:
        self.finished_at = utc_now()
        if fatal_error:
            self.status = JobStatus.FAILED
            self.error_summary = fatal_error
        elif self.failed_count > 0:
            self.status = JobStatus.PARTIAL_FAILED
            self.error_summary = f"{self.failed_count} article(s) failed during ingestion."
        else:
            self.status = JobStatus.COMPLETED


@dataclass
class IngestionLog:
    job_id: UUID
    action: IngestionAction
    message: str
    article_id: Optional[UUID] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=utc_now)

