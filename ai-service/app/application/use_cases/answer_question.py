from __future__ import annotations

from app.application.ports import LLMPort, LLMResponse
from app.domain.exceptions import DomainException
from app.infrastructure.logging import get_logger

logger = get_logger(__name__)


class AnswerQuestionUseCase:
    def __init__(self, llm: LLMPort, vector_store_id: str) -> None:
        self._llm = llm
        self._vector_store_id = vector_store_id.strip()

    def execute(self, question: str) -> LLMResponse:
        cleaned = question.strip()
        if not cleaned:
            raise DomainException("Question cannot be empty.", code="EMPTY_QUESTION")
        if not self._vector_store_id:
            raise DomainException(
                "OPENAI_VECTOR_STORE_ID is not configured. Run ingestion first.",
                code="VECTOR_STORE_UNCONFIGURED",
            )

        result = self._llm.answer_question(
            question=cleaned,
            vector_store_id=self._vector_store_id,
        )
        logger.info(
            "Answered OptiBot question",
            extra={
                "extra_fields": {
                    "model": result.model,
                    "latency_ms": result.latency_ms,
                    "input_tokens": result.input_tokens,
                    "output_tokens": result.output_tokens,
                    "citations_count": len(result.citations),
                }
            },
        )
        return result

