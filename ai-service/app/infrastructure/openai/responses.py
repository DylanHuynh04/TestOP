from __future__ import annotations

import re
import time
from typing import Any, Optional

from openai import OpenAI

from app.application.ports import LLMResponse
from app.domain.exceptions import ExternalServiceError
from app.domain.value_objects import Citation

# Mandatory system prompt (verbatim from take-home specification)
OPTIBOT_SYSTEM_PROMPT = (
    "You are OptiBot, the customer-support bot for OptiSigns.com.\n"
    "• Tone: helpful, factual, concise.\n"
    "• Only answer using the uploaded docs.\n"
    "• Max 5 bullet points; else link to the doc.\n"
    '• Cite up to 3 "Article URL:" lines per reply.'
)

_ARTICLE_URL_RE = re.compile(r"Article URL:\s*(https?://\S+)", re.IGNORECASE)


def extract_citations(text: str, retrieved_texts: Optional[list[str]] = None, limit: int = 3) -> list[Citation]:
    """Extracts up to `limit` unique Article URL citations from answer text or retrieved chunks."""
    seen: set[str] = set()
    citations: list[Citation] = []

    def _collect(source: str) -> None:
        for match in _ARTICLE_URL_RE.finditer(source):
            url = match.group(1).rstrip(").,;\"'")
            if url in seen:
                continue
            seen.add(url)
            slug_part = url.rstrip("/").split("/")[-1]
            title = slug_part.replace("-", " ").title() if slug_part else "OptiSigns Support Article"
            citations.append(Citation(title=title, url=url))
            if len(citations) >= limit:
                return

    _collect(text)
    if len(citations) < limit and retrieved_texts:
        for chunk in retrieved_texts:
            if len(citations) >= limit:
                break
            _collect(chunk)

    return citations[:limit]


def _extract_retrieved_texts(response: Any) -> list[str]:
    texts: list[str] = []
    output_items = getattr(response, "output", None) or []
    for item in output_items:
        if getattr(item, "type", None) != "file_search_call":
            continue
        for result in getattr(item, "results", None) or []:
            text = getattr(result, "text", None)
            if isinstance(text, str) and text:
                texts.append(text)
    return texts


class OpenAIResponseAdapter:
    """Grounded RAG answer generator using OpenAI Responses API + hosted file_search."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        client: Optional[Any] = None,
    ) -> None:
        if not api_key and client is None:
            raise ExternalServiceError("OPENAI", "OPENAI_API_KEY is not configured.")
        self._client = client or OpenAI(api_key=api_key, timeout=30.0, max_retries=2)
        self._model = model

    def answer_question(self, question: str, vector_store_id: str) -> LLMResponse:
        start = time.perf_counter()
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=OPTIBOT_SYSTEM_PROMPT,
                input=question,
                tools=[
                    {
                        "type": "file_search",
                        "vector_store_ids": [vector_store_id],
                        "max_num_results": 8,
                    }
                ],
                include=["file_search_call.results"],
            )
        except Exception as exc:
            raise ExternalServiceError("OPENAI", f"Responses API call failed: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        answer_text = (getattr(response, "output_text", None) or "").strip()
        if not answer_text:
            answer_text = (
                "I could not find this in the uploaded OptiSigns documentation. "
                "Please visit https://support.optisigns.com for more help."
            )

        retrieved_texts = _extract_retrieved_texts(response)
        citations = extract_citations(answer_text, retrieved_texts=retrieved_texts, limit=3)

        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", None) if usage else None
        output_tokens = getattr(usage, "output_tokens", None) if usage else None

        return LLMResponse(
            answer=answer_text,
            citations=citations,
            model=self._model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )

