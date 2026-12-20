from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import DomainException, ExternalServiceError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ExternalServiceError)
    async def handle_external_error(_: Request, exc: ExternalServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "requestId": f"req_{uuid4().hex[:12]}",
                }
            },
        )

    @app.exception_handler(DomainException)
    async def handle_domain_error(_: Request, exc: DomainException) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "requestId": f"req_{uuid4().hex[:12]}",
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred in the AI service.",
                    "requestId": f"req_{uuid4().hex[:12]}",
                }
            },
        )

