from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.application.use_cases.answer_question import AnswerQuestionUseCase
from app.infrastructure.config import Settings, get_settings
from app.infrastructure.provider_factory import build_fault_tolerant_llm
from app.presentation.dependencies import verify_service_token

router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(verify_service_token)])


class AskQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class CitationDTO(BaseModel):
    title: str
    url: str


class UsageDTO(BaseModel):
    inputTokens: int | None = None
    outputTokens: int | None = None


class AskQuestionResponse(BaseModel):
    answer: str
    citations: list[CitationDTO]
    model: str
    usage: UsageDTO
    latencyMs: int


@router.post("/ask", response_model=AskQuestionResponse)
def ask_question(
    payload: AskQuestionRequest,
    settings: Settings = Depends(get_settings),
) -> AskQuestionResponse:
    llm_adapter, store_id = build_fault_tolerant_llm(settings)
    use_case = AnswerQuestionUseCase(
        llm=llm_adapter,
        vector_store_id=store_id,
    )
    result = use_case.execute(payload.question)
    return AskQuestionResponse(
        answer=result.answer,
        citations=[CitationDTO(title=c.title, url=c.url) for c in result.citations],
        model=result.model,
        usage=UsageDTO(inputTokens=result.input_tokens, outputTokens=result.output_tokens),
        latencyMs=result.latency_ms,
    )
