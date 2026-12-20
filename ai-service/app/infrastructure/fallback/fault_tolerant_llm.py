from __future__ import annotations

from dataclasses import dataclass

from app.application.ports import LLMPort, LLMResponse
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class LLMProviderCandidate:
    name: str
    adapter: LLMPort
    store_id: str


class FaultTolerantLLMAdapter:
    """
    Executes an ordered chain of LLM providers.
    Automatically falls back when the primary provider hits quota (429), timeout, or 5xx errors.
    """

    def __init__(self, candidates: list[LLMProviderCandidate]) -> None:
        if not candidates:
            raise ExternalServiceError(
                "AI",
                "No AI providers are configured. Set GEMINI_API_KEY, POLLINATIONS_API_KEY, or OPENAI_API_KEY.",
            )
        self._candidates = candidates

    def answer_question(self, question: str, vector_store_id: str = "") -> LLMResponse:
        errors: list[str] = []

        for idx, candidate in enumerate(self._candidates):
            target_store = candidate.store_id or vector_store_id
            try:
                response = candidate.adapter.answer_question(
                    question=question,
                    vector_store_id=target_store,
                )
                if idx > 0:
                    logger.warning(
                        "Answered via fallback AI provider",
                        extra={
                            "extra_fields": {
                                "fallback_provider": candidate.name,
                                "model": response.model,
                                "prior_errors": errors,
                            }
                        },
                    )
                return response
            except Exception as exc:
                err_msg = f"{candidate.name}: {exc}"
                errors.append(err_msg)
                logger.warning(
                    "AI provider failed; trying next fallback",
                    extra={"extra_fields": {"provider": candidate.name, "error": str(exc)}},
                )

        raise ExternalServiceError(
            "AI",
            "All configured AI providers failed: " + " | ".join(errors),
        )

