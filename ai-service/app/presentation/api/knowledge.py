from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.domain.value_objects import SyncStatus
from app.infrastructure.config import Settings, get_settings
from app.infrastructure.db.repositories import SqlAlchemyArticleRepository
from app.infrastructure.db.session import get_session_factory
from app.presentation.dependencies import verify_service_token

router = APIRouter(prefix="/articles", tags=["knowledge"], dependencies=[Depends(verify_service_token)])


def _list_from_local_state(
    articles_dir: str,
    q: Optional[str],
    status: Optional[SyncStatus],
    page: int,
    page_size: int,
) -> dict[str, object]:
    root = Path(articles_dir)
    state_file = root / ".sync_state.json"
    items: list[dict[str, object]] = []

    if state_file.exists():
        try:
            raw = json.loads(state_file.read_text(encoding="utf-8"))
            for ext_id, rec in raw.items():
                title = str(rec.get("title") or rec.get("slug") or ext_id)
                slug = str(rec.get("slug") or ext_id)
                sync_status = str(rec.get("sync_status") or "PENDING")
                if q and q.lower() not in title.lower() and q.lower() not in slug.lower():
                    continue
                if status and sync_status != status.value:
                    continue
                md_path = root / f"{slug}.md"
                mtime = (
                    datetime.fromtimestamp(md_path.stat().st_mtime, tz=timezone.utc).isoformat()
                    if md_path.exists()
                    else datetime.now(timezone.utc).isoformat()
                )
                items.append(
                    {
                        "id": str(rec.get("id") or ext_id),
                        "externalId": int(ext_id),
                        "slug": slug,
                        "title": title,
                        "sourceUrl": str(rec.get("source_url") or ""),
                        "locale": "en-us",
                        "currentSha256": str(rec.get("sha256") or ""),
                        "syncStatus": sync_status,
                        "sourceUpdatedAt": None,
                        "updatedAt": mtime,
                    }
                )
        except Exception:
            items = []

    total = len(items)
    start = max(page - 1, 0) * page_size
    return {
        "items": items[start : start + page_size],
        "total": total,
        "page": page,
        "pageSize": page_size,
    }


@router.get("")
def list_articles(
    q: Optional[str] = Query(default=None),
    status: Optional[SyncStatus] = Query(default=None),
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=100),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    try:
        repo = SqlAlchemyArticleRepository(get_session_factory())
        items, total = repo.list_articles(query=q, status=status, page=page, page_size=pageSize)
        return {
            "items": [
                {
                    "id": str(a.id),
                    "externalId": a.external_id,
                    "slug": a.slug,
                    "title": a.title,
                    "sourceUrl": a.source_url,
                    "locale": a.locale,
                    "currentSha256": a.current_sha256,
                    "syncStatus": a.sync_status.value,
                    "sourceUpdatedAt": a.source_updated_at.isoformat() if a.source_updated_at else None,
                    "updatedAt": a.updated_at.isoformat(),
                }
                for a in items
            ],
            "total": total,
            "page": page,
            "pageSize": pageSize,
        }
    except Exception:
        # Fallback to local .sync_state.json when PostgreSQL is not running
        return _list_from_local_state(
            articles_dir=settings.articles_output_dir,
            q=q,
            status=status,
            page=page,
            page_size=pageSize,
        )
