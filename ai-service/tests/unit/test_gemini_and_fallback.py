from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.application.ports import LLMResponse
from app.domain.exceptions import ExternalServiceError
from app.domain.value_objects import Citation
from app.infrastructure.fallback.fault_tolerant_llm import (
    FaultTolerantLLMAdapter,
    LLMProviderCandidate,
)
from app.infrastructure.fallback.local_retriever import retrieve_relevant_markdown
from app.infrastructure.fallback.pollinations import PollinationsResponseAdapter
from app.infrastructure.gemini.file_search_store import GeminiFileSearchStoreAdapter
from app.infrastructure.gemini.responses import GeminiResponseAdapter
from app.infrastructure.openai.responses import OPTIBOT_SYSTEM_PROMPT


def test_gemini_file_search_store_uploads_and_polls() -> None:
    calls = {}

    class FakeStores:
        def create(self, config):
            calls["display_name"] = config["display_name"]
            return SimpleNamespace(name="fileSearchStores/store-123")

        def upload_to_file_search_store(self, file, file_search_store_name, config):
            calls["store_name"] = file_search_store_name
            calls["doc_name"] = config["display_name"]
            return SimpleNamespace(
                done=True,
                error=None,
                response=SimpleNamespace(document_name="fileSearchStores/store-123/documents/doc-1"),
            )

    fake_client = SimpleNamespace(file_search_stores=FakeStores(), operations=SimpleNamespace())
    adapter = GeminiFileSearchStoreAdapter(api_key="", client=fake_client)
    res = adapter.upload_markdown("youtube.md", "# YouTube\nArticle URL: https://support.optisigns.com/1")

    assert res.vector_store_id == "fileSearchStores/store-123"
    assert res.openai_file_id == "fileSearchStores/store-123/documents/doc-1"
    assert res.status == "completed"
    assert res.chunk_count == 1


def test_gemini_response_adapter_uses_file_search_tool() -> None:
    captured = {}

    class FakeModels:
        def generate_content(self, model, contents, config):
            captured["model"] = model
            captured["contents"] = contents
            captured["instruction"] = config.system_instruction
            return SimpleNamespace(
                text="- Go to Files/Assets -> Apps -> YouTube.\nArticle URL: https://support.optisigns.com/hc/en-us/articles/360016379573",
                candidates=[],
                usage_metadata=SimpleNamespace(prompt_token_count=90, candidates_token_count=25),
            )

    fake_client = SimpleNamespace(models=FakeModels())
    adapter = GeminiResponseAdapter(api_key="", model="gemini-2.0-flash", client=fake_client)
    res = adapter.answer_question("How do I add a YouTube video?", "fileSearchStores/store-123")

    assert captured["model"] == "gemini-2.0-flash"
    assert captured["instruction"] == OPTIBOT_SYSTEM_PROMPT
    assert res.citations[0].url == "https://support.optisigns.com/hc/en-us/articles/360016379573"
    assert res.input_tokens == 90


def test_local_retriever_and_pollinations_fallback(tmp_path: Path) -> None:
    (tmp_path / "youtube-guide.md").write_text(
        "# How to Add a YouTube Video\n\nArticle URL: https://support.optisigns.com/hc/en-us/articles/1\n\nPaste the YouTube URL.",
        encoding="utf-8",
    )
    (tmp_path / "billing.md").write_text(
        "# Billing FAQ\n\nArticle URL: https://support.optisigns.com/hc/en-us/articles/2\n\nInvoices.",
        encoding="utf-8",
    )

    docs = retrieve_relevant_markdown("How do I add a YouTube video?", articles_dir=str(tmp_path))
    assert len(docs) == 1
    assert docs[0].slug == "youtube-guide"

    class FakeCompletions:
        def create(self, model, messages, temperature):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content="- Paste the YouTube URL.\nArticle URL: https://support.optisigns.com/hc/en-us/articles/1"
                        )
                    )
                ],
                usage=SimpleNamespace(prompt_tokens=80, completion_tokens=20),
            )

    fake_oai = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    pollinations = PollinationsResponseAdapter(
        api_key="",
        articles_dir=str(tmp_path),
        client=fake_oai,
    )
    res = pollinations.answer_question("How do I add a YouTube video?")
    assert res.model == "pollinations:openai"
    assert res.citations[0].url == "https://support.optisigns.com/hc/en-us/articles/1"


def test_fault_tolerant_llm_falls_back_on_quota_error() -> None:
    class QuotaExhaustedGemini:
        def answer_question(self, question: str, vector_store_id: str) -> LLMResponse:
            raise ExternalServiceError("GEMINI", "429 RESOURCE_EXHAUSTED: Quota exceeded")

    class WorkingPollinations:
        def answer_question(self, question: str, vector_store_id: str) -> LLMResponse:
            return LLMResponse(
                answer="- Open Files/Assets -> YouTube.\nArticle URL: https://support.optisigns.com/1",
                citations=[Citation(title="YouTube", url="https://support.optisigns.com/1")],
                model="pollinations:openai",
            )

    chain = FaultTolerantLLMAdapter(
        [
            LLMProviderCandidate(name="gemini:gemini-2.0-flash", adapter=QuotaExhaustedGemini(), store_id="s1"),
            LLMProviderCandidate(name="pollinations:openai", adapter=WorkingPollinations(), store_id="local"),
        ]
    )
    res = chain.answer_question("How do I add a YouTube video?")
    assert res.model == "pollinations:openai"
    assert len(res.citations) == 1

