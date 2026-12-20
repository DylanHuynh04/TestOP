from __future__ import annotations

import time
from typing import Any, Optional

from google import genai
from google.genai import types

from app.application.ports import LLMResponse
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.openai.responses import OPTIBOT_SYSTEM_PROMPT, extract_citations


def _extract_grounding_texts(response: Any) -> list[str]:
    texts: list[str] = []
    candidates = getattr(response, "candidates", None) or []
    for cand in candidates:
        gm = getattr(cand, "grounding_metadata", None)
        if not gm:
            continue
        for chunk in getattr(gm, "grounding_chunks", None) or []:
            ctx = getattr(chunk, "retrieved_context", None)
            text = getattr(ctx, "text", None) if ctx else None
            if isinstance(text, str) and text:
                texts.append(text)
    return texts


class GeminiResponseAdapter:
    """Grounded RAG answer generator using Google Gemini + FileSearchStore."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        client: Optional[Any] = None,
    ) -> None:
        if not api_key and client is None:
            raise ExternalServiceError("GEMINI", "GEMINI_API_KEY is not configured.")
        self._client = client or genai.Client(api_key=api_key)
        self._model = model

    def answer_question(self, question: str, vector_store_id: str) -> LLMResponse:
        start = time.perf_counter()
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=question,
                config=types.GenerateContentConfig(
                    system_instruction=OPTIBOT_SYSTEM_PROMPT,
                    tools=[
                        types.Tool(
                            file_search=types.FileSearch(
                                file_search_store_names=[vector_store_id]
                            )
                        )
                    ],
                ),
            )
        except Exception as exc:
            raise ExternalServiceError("GEMINI", f"Gemini generate_content failed: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        answer_text = (getattr(response, "text", None) or "").strip()
        if not answer_text:
            answer_text = (
                "I could not find this in the uploaded OptiSigns documentation. "
                "Please visit https://support.optisigns.com for more help."
            )

        grounding_texts = _extract_grounding_texts(response)
        citations = extract_citations(answer_text, retrieved_texts=grounding_texts, limit=3)

        usage = getattr(response, "usage_metadata", None)
        input_tokens = getattr(usage, "prompt_token_count", None) if usage else None
        output_tokens = getattr(usage, "candidates_token_count", None) if usage else None

        return LLMResponse(
            answer=answer_text,
            citations=citations,
            model=self._model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )

