from __future__ import annotations

from fastapi import APIRouter, Depends

from app.infrastructure.config import Settings, get_settings
from app.infrastructure.db.session import check_database_health
from app.infrastructure.provider_factory import _clean_key, resolve_active_provider

router = APIRouter(tags=["health"])


@router.get("/health")
def get_health(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    db_ok, db_detail = check_database_health()
    provider = resolve_active_provider(settings)
    store_id = (
        settings.gemini_file_search_store
        if provider == "gemini"
        else settings.openai_vector_store_id
    ) or None
    vs_status = "configured" if store_id else "unconfigured"
    overall = "ok" if db_ok else "degraded"

    return {
        "status": overall,
        "service": "ai-service",
        "provider": provider,
        "db": {"status": "ok" if db_ok else "error", "detail": db_detail},
        "vectorStore": {
            "id": store_id,
            "status": vs_status,
            "provider": provider,
            "geminiKeyConfigured": bool(_clean_key(settings.gemini_api_key)),
            "pollinationsKeyConfigured": bool(_clean_key(settings.pollinations_api_key)),
            "openaiKeyConfigured": bool(_clean_key(settings.openai_api_key)),
        },
    }
