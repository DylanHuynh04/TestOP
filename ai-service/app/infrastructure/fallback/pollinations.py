from __future__ import annotations

import time
from typing import Any, Optional

from openai import OpenAI

from app.application.ports import LLMResponse
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.fallback.local_retriever import retrieve_relevant_markdown
from app.infrastructure.openai.responses import OPTIBOT_SYSTEM_PROMPT, extract_citations


class PollinationsResponseAdapter:
    """
    Fault-tolerant fallback using Pollinations.ai OpenAI-compatible text endpoint
    grounded with local Markdown retrieval from data/articles/*.md.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://gen.pollinations.ai/v1",
        model: str = "openai",
        articles_dir: str = "./data/articles",
        client: Optional[Any] = None,
    ) -> None:
        if not api_key and client is None:
            raise ExternalServiceError("POLLINATIONS", "POLLINATIONS_API_KEY is not configured.")
        self._client = client or OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=30.0,
            max_retries=1,
        )
        self._model = model
        self._articles_dir = articles_dir

    def answer_question(self, question: str, vector_store_id: str = "") -> LLMResponse:
        start = time.perf_counter()
        docs = retrieve_relevant_markdown(question, articles_dir=self._articles_dir, top_k=3)
        if not docs:
            return LLMResponse(
                answer=(
                    "I could not find relevant documentation in the local knowledge base. "
                    "Please check https://support.optisigns.com for more details."
                ),
                citations=[],
                model=f"pollinations:{self._model}",
                latency_ms=int((time.perf_counter() - start) * 1000),
            )

        context_block = "\n\n---\n\n".join(doc.content for doc in docs)
        user_prompt = (
            "Use ONLY the following OptiSigns documentation excerpts to answer the question.\n\n"
            f"{context_block}\n\n"
            f"Question: {question}"
        )

        try:
            completion = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": OPTIBOT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
            )
        except Exception as exc:
            raise ExternalServiceError("POLLINATIONS", f"Pollinations API failed: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        answer_text = (completion.choices[0].message.content or "").strip()
        citations = extract_citations(
            answer_text,
            retrieved_texts=[d.content for d in docs],
            limit=3,
        )

        usage = getattr(completion, "usage", None)
        input_tokens = getattr(usage, "prompt_tokens", None) if usage else None
        output_tokens = getattr(usage, "completion_tokens", None) if usage else None

        return LLMResponse(
            answer=answer_text,
            citations=citations,
            model=f"pollinations:{self._model}",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )

