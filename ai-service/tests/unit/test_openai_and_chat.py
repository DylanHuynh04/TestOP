from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.application.ports import LLMResponse
from app.application.use_cases.answer_question import AnswerQuestionUseCase
from app.domain.exceptions import DomainException
from app.domain.value_objects import Citation
from app.infrastructure.openai.responses import (
    OPTIBOT_SYSTEM_PROMPT,
    OpenAIResponseAdapter,
    extract_citations,
)
from app.infrastructure.openai.vector_store import (
    OpenAIVectorStoreAdapter,
    estimate_chunk_count,
)


def test_optibot_system_prompt_matches_assignment_verbatim() -> None:
    expected = (
        "You are OptiBot, the customer-support bot for OptiSigns.com.\n"
        "• Tone: helpful, factual, concise.\n"
        "• Only answer using the uploaded docs.\n"
        "• Max 5 bullet points; else link to the doc.\n"
        '• Cite up to 3 "Article URL:" lines per reply.'
    )
    assert OPTIBOT_SYSTEM_PROMPT == expected


def test_extract_citations_deduplicates_and_caps_at_three() -> None:
    text = """
    - Step 1
    Article URL: https://support.optisigns.com/hc/en-us/articles/1-youtube
    Article URL: https://support.optisigns.com/hc/en-us/articles/1-youtube
    Article URL: https://support.optisigns.com/hc/en-us/articles/2-playlists
    Article URL: https://support.optisigns.com/hc/en-us/articles/3-schedules
    Article URL: https://support.optisigns.com/hc/en-us/articles/4-extra
    """
    citations = extract_citations(text)
    assert len(citations) == 3
    assert [c.url for c in citations] == [
        "https://support.optisigns.com/hc/en-us/articles/1-youtube",
        "https://support.optisigns.com/hc/en-us/articles/2-playlists",
        "https://support.optisigns.com/hc/en-us/articles/3-schedules",
    ]


def test_estimate_chunk_count_handles_short_and_long_text() -> None:
    assert estimate_chunk_count("", 800, 200) == 0
    assert estimate_chunk_count("short article", 800, 200) == 1
    long_text = "word " * 1600  # ~8000 chars -> ~2000 tokens
    assert estimate_chunk_count(long_text, 800, 200) == 3


def test_vector_store_adapter_uploads_and_polls() -> None:
    created_calls = {}

    class FakeFiles:
        def create(self, file, purpose):
            created_calls["purpose"] = purpose
            created_calls["filename"] = file[0]
            return SimpleNamespace(id="file_abc")

        def delete(self, file_id):
            created_calls["deleted_file"] = file_id

    class FakeVSFiles:
        def create_and_poll(self, vector_store_id, file_id, chunking_strategy, attributes):
            created_calls["vs_id"] = vector_store_id
            created_calls["file_id"] = file_id
            created_calls["chunking"] = chunking_strategy
            return SimpleNamespace(status="completed")

    class FakeVS:
        files = FakeVSFiles()

        def create(self, name):
            return SimpleNamespace(id="vs_created_1")

    fake_client = SimpleNamespace(files=FakeFiles(), vector_stores=FakeVS())
    adapter = OpenAIVectorStoreAdapter(api_key="", client=fake_client)
    res = adapter.upload_markdown("youtube.md", "# YouTube\nArticle URL: https://x.com/1")

    assert res.vector_store_id == "vs_created_1"
    assert res.openai_file_id == "file_abc"
    assert res.status == "completed"
    assert res.chunk_count == 1
    assert created_calls["purpose"] == "assistants"


def test_answer_question_use_case_validation_and_success() -> None:
    class FakeLLM:
        def answer_question(self, question: str, vector_store_id: str) -> LLMResponse:
            return LLMResponse(
                answer="- Open Files/Assets\nArticle URL: https://support.optisigns.com/hc/en-us/articles/1",
                citations=[Citation(title="YouTube", url="https://support.optisigns.com/hc/en-us/articles/1")],
                model="gpt-4o-mini",
                input_tokens=120,
                output_tokens=45,
                latency_ms=350,
            )

    with pytest.raises(DomainException):
        AnswerQuestionUseCase(llm=FakeLLM(), vector_store_id="vs_1").execute("   ")

    with pytest.raises(DomainException):
        AnswerQuestionUseCase(llm=FakeLLM(), vector_store_id="").execute("How do I add a YouTube video?")

    res = AnswerQuestionUseCase(llm=FakeLLM(), vector_store_id="vs_1").execute("How do I add a YouTube video?")
    assert len(res.citations) == 1
    assert res.latency_ms == 350


def test_openai_response_adapter_uses_file_search_tool() -> None:
    captured = {}

    class FakeResponses:
        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                output_text="- Go to Files/Assets → Apps → YouTube.\nArticle URL: https://support.optisigns.com/hc/en-us/articles/360016379573",
                output=[],
                usage=SimpleNamespace(input_tokens=100, output_tokens=30),
            )

    fake_client = SimpleNamespace(responses=FakeResponses())
    adapter = OpenAIResponseAdapter(api_key="", model="gpt-4o-mini", client=fake_client)
    res = adapter.answer_question("How do I add a YouTube video?", "vs_test")

    assert captured["instructions"] == OPTIBOT_SYSTEM_PROMPT
    assert captured["tools"][0]["type"] == "file_search"
    assert captured["tools"][0]["vector_store_ids"] == ["vs_test"]
    assert res.citations[0].url == "https://support.optisigns.com/hc/en-us/articles/360016379573"

