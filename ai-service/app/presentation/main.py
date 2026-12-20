from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.infrastructure.config import get_settings
from app.infrastructure.logging import configure_logging, get_logger
from app.presentation.api.chat import router as chat_router
from app.presentation.api.errors import register_exception_handlers
from app.presentation.api.health import router as health_router
from app.presentation.api.ingestion import router as ingestion_router
from app.presentation.api.knowledge import router as knowledge_router

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("AI Service started", extra={"extra_fields": {"event": "startup"}})
    yield
    logger.info("AI Service shutting down", extra={"extra_fields": {"event": "shutdown"}})


def create_app() -> FastAPI:
    app = FastAPI(
        title="Beacon RAG AI Service",
        version="0.1.0",
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(health_router, prefix="/internal/v1")
    app.include_router(chat_router, prefix="/internal/v1")
    app.include_router(knowledge_router, prefix="/internal/v1")
    app.include_router(ingestion_router, prefix="/internal/v1")
    return app


app = create_app()
