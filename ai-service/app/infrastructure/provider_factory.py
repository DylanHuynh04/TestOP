from __future__ import annotations

from typing import Optional

from app.application.ports import LLMPort, VectorStorePort
from app.infrastructure.config import Settings
from app.infrastructure.fallback.fault_tolerant_llm import (
    FaultTolerantLLMAdapter,
    LLMProviderCandidate,
)
from app.infrastructure.fallback.pollinations import PollinationsResponseAdapter
from app.infrastructure.gemini.file_search_store import GeminiFileSearchStoreAdapter
from app.infrastructure.gemini.responses import GeminiResponseAdapter
from app.infrastructure.openai.responses import OpenAIResponseAdapter
from app.infrastructure.openai.vector_store import OpenAIVectorStoreAdapter


_PLACEHOLDER_PREFIXES = ("sk-your-", "your_", "change_me")


def _clean_key(value: str) -> str:
    cleaned = value.strip()
    if not cleaned or any(cleaned.startswith(p) for p in _PLACEHOLDER_PREFIXES):
        return ""
    return cleaned


def resolve_active_provider(settings: Settings) -> str:
    mode = settings.ai_provider.strip().lower()
    if mode in ("gemini", "openai"):
        return mode
    if _clean_key(settings.gemini_api_key):
        return "gemini"
    if _clean_key(settings.openai_api_key):
        return "openai"
    return "unconfigured"


def build_vector_store(settings: Settings, override_api_key: str = "") -> Optional[VectorStorePort]:
    provider = resolve_active_provider(settings)
    if provider == "gemini":
        key = _clean_key(override_api_key) or _clean_key(settings.gemini_api_key)
        if not key:
            return None
        return GeminiFileSearchStoreAdapter(
            api_key=key,
            store_name=settings.gemini_file_search_store,
            store_display_name=settings.gemini_store_display_name,
        )

    key = _clean_key(override_api_key) or _clean_key(settings.openai_api_key)
    if not key:
        return None
    return OpenAIVectorStoreAdapter(
        api_key=key,
        vector_store_id=settings.openai_vector_store_id,
        vector_store_name=settings.openai_vector_store_name,
        chunk_max_tokens=settings.openai_chunk_max_tokens,
        chunk_overlap_tokens=settings.openai_chunk_overlap_tokens,
    )


def build_fault_tolerant_llm(settings: Settings) -> tuple[LLMPort, str]:
    """Builds the ordered fallback chain: Gemini primary -> Gemini secondary -> Pollinations -> OpenAI."""
    candidates: list[LLMProviderCandidate] = []
    primary_store_id = ""

    gemini_key = _clean_key(settings.gemini_api_key)
    gemini_store = settings.gemini_file_search_store.strip()
    openai_key = _clean_key(settings.openai_api_key)
    openai_store = settings.openai_vector_store_id.strip()
    pollinations_key = _clean_key(settings.pollinations_api_key)

    if gemini_key and gemini_store:
        primary_store_id = primary_store_id or gemini_store
        candidates.append(
            LLMProviderCandidate(
                name=f"gemini:{settings.gemini_model}",
                adapter=GeminiResponseAdapter(api_key=gemini_key, model=settings.gemini_model),
                store_id=gemini_store,
            )
        )
        if settings.gemini_fallback_model and settings.gemini_fallback_model != settings.gemini_model:
            candidates.append(
                LLMProviderCandidate(
                    name=f"gemini:{settings.gemini_fallback_model}",
                    adapter=GeminiResponseAdapter(
                        api_key=gemini_key, model=settings.gemini_fallback_model
                    ),
                    store_id=gemini_store,
                )
            )

    if pollinations_key:
        primary_store_id = primary_store_id or "local-markdown"
        candidates.append(
            LLMProviderCandidate(
                name=f"pollinations:{settings.pollinations_model}",
                adapter=PollinationsResponseAdapter(
                    api_key=pollinations_key,
                    base_url=settings.pollinations_base_url,
                    model=settings.pollinations_model,
                    articles_dir=settings.articles_output_dir,
                ),
                store_id="local-markdown",
            )
        )

    if openai_key and openai_store:
        primary_store_id = primary_store_id or openai_store
        candidates.append(
            LLMProviderCandidate(
                name=f"openai:{settings.openai_model}",
                adapter=OpenAIResponseAdapter(api_key=openai_key, model=settings.openai_model),
                store_id=openai_store,
            )
        )

    return FaultTolerantLLMAdapter(candidates), primary_store_id

