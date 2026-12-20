from __future__ import annotations

import pytest

from app.domain.entities import Article, IngestionJob
from app.domain.exceptions import InvalidContentHashError
from app.domain.value_objects import ContentHash, IngestionAction, JobStatus, JobTriggerType, SyncStatus


def test_content_hash_from_text_is_deterministic() -> None:
    h1 = ContentHash.from_text("# Hello OptiSigns")
    h2 = ContentHash.from_text("# Hello OptiSigns")
    h3 = ContentHash.from_text("# Hello Different")

    assert h1 == h2
    assert h1.matches(h2)
    assert not h1.matches(h3)
    assert len(h1.value) == 64


def test_invalid_content_hash_raises() -> None:
    with pytest.raises(InvalidContentHashError):
        ContentHash("not-a-sha256")


def test_article_detects_change_and_marks_synced() -> None:
    initial = ContentHash.from_text("v1")
    updated = ContentHash.from_text("v2")

    article = Article(
        external_id=101,
        slug="add-youtube-video",
        title="How to Add a YouTube Video",
        source_url="https://support.optisigns.com/hc/en-us/articles/101",
        current_sha256=initial.value,
    )

    assert not article.has_content_changed(initial)
    assert article.has_content_changed(updated)

    article.mark_synced(updated)
    assert article.sync_status == SyncStatus.SYNCED
    assert not article.has_content_changed(updated)


def test_ingestion_job_tracks_counts_and_partial_failure() -> None:
    job = IngestionJob(trigger_type=JobTriggerType.CLI)
    job.record(IngestionAction.ADDED, chunks=4)
    job.record(IngestionAction.UPDATED, chunks=2)
    job.record(IngestionAction.SKIPPED)
    job.finalize()

    assert job.status == JobStatus.COMPLETED
    assert job.added_count == 1
    assert job.updated_count == 1
    assert job.skipped_count == 1
    assert job.total_chunks_embedded == 6

    partial = IngestionJob(trigger_type=JobTriggerType.CRON)
    partial.record(IngestionAction.FAILED)
    partial.finalize()
    assert partial.status == JobStatus.PARTIAL_FAILED

