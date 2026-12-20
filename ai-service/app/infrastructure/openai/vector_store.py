from __future__ import annotations

import io
import math
from typing import Any, Optional

from openai import OpenAI

from app.application.ports import VectorUploadResult
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.logging import get_logger

logger = get_logger(__name__)


def estimate_chunk_count(text: str, max_chunk_tokens: int, overlap_tokens: int) -> int:
    """Deterministic local chunk estimate (~4 chars/token) matching OpenAI static chunking."""
    if not text.strip():
        return 0
    approx_tokens = max(1, len(text) // 4)
    stride = max(1, max_chunk_tokens - overlap_tokens)
    if approx_tokens <= max_chunk_tokens:
        return 1
    return 1 + math.ceil((approx_tokens - max_chunk_tokens) / stride)


class OpenAIVectorStoreAdapter:
    """Manages programmatic file upload and indexing in an OpenAI Vector Store."""

    def __init__(
        self,
        api_key: str,
        vector_store_id: str = "",
        vector_store_name: str = "optibot-kb-store",
        chunk_max_tokens: int = 800,
        chunk_overlap_tokens: int = 200,
        client: Optional[Any] = None,
    ) -> None:
        if not api_key and client is None:
            raise ExternalServiceError("OPENAI", "OPENAI_API_KEY is not configured.")
        self._client = client or OpenAI(api_key=api_key, timeout=60.0, max_retries=3)
        self._vector_store_id = vector_store_id.strip()
        self._vector_store_name = vector_store_name
        self._chunk_max_tokens = chunk_max_tokens
        self._chunk_overlap_tokens = chunk_overlap_tokens

    @property
    def vector_store_id(self) -> str:
        return self._vector_store_id

    def ensure_vector_store(self) -> str:
        if self._vector_store_id:
            return self._vector_store_id
        try:
            vs = self._client.vector_stores.create(name=self._vector_store_name)
            self._vector_store_id = vs.id
            logger.info(
                "Created OpenAI Vector Store",
                extra={"extra_fields": {"vector_store_id": vs.id, "name": self._vector_store_name}},
            )
            return vs.id
        except Exception as exc:
            raise ExternalServiceError("OPENAI", f"Failed to create vector store: {exc}") from exc

    def upload_markdown(
        self,
        filename: str,
        content: str,
        attributes: Optional[dict[str, str]] = None,
    ) -> VectorUploadResult:
        vs_id = self.ensure_vector_store()
        try:
            file_bytes = io.BytesIO(content.encode("utf-8"))
            uploaded = self._client.files.create(
                file=(filename, file_bytes),
                purpose="assistants",
            )

            vs_file = self._client.vector_stores.files.create_and_poll(
                vector_store_id=vs_id,
                file_id=uploaded.id,
                chunking_strategy={
                    "type": "static",
                    "static": {
                        "max_chunk_size_tokens": self._chunk_max_tokens,
                        "chunk_overlap_tokens": self._chunk_overlap_tokens,
                    },
                },
                attributes=attributes or {},
            )

            chunk_count = estimate_chunk_count(
                content,
                max_chunk_tokens=self._chunk_max_tokens,
                overlap_tokens=self._chunk_overlap_tokens,
            )
            logger.info(
                "Uploaded and indexed markdown file in Vector Store",
                extra={
                    "extra_fields": {
                        "vector_store_id": vs_id,
                        "openai_file_id": uploaded.id,
                        "filename": filename,
                        "status": vs_file.status,
                        "estimated_chunks": chunk_count,
                    }
                },
            )
            return VectorUploadResult(
                vector_store_id=vs_id,
                openai_file_id=uploaded.id,
                status=vs_file.status,
                chunk_count=chunk_count,
            )
        except ExternalServiceError:
            raise
        except Exception as exc:
            raise ExternalServiceError(
                "OPENAI", f"Failed to upload/index {filename}: {exc}"
            ) from exc

    def delete_file(self, openai_file_id: str) -> None:
        vs_id = self._vector_store_id
        if vs_id:
            try:
                self._client.vector_stores.files.delete(
                    vector_store_id=vs_id,
                    file_id=openai_file_id,
                )
            except Exception as exc:
                logger.warning(
                    "Could not detach file from vector store",
                    extra={"extra_fields": {"file_id": openai_file_id, "error": str(exc)}},
                )
        try:
            self._client.files.delete(openai_file_id)
        except Exception as exc:
            logger.warning(
                "Could not delete file from OpenAI Files API",
                extra={"extra_fields": {"file_id": openai_file_id, "error": str(exc)}},
            )

    def get_status(self) -> dict[str, str]:
        if not self._vector_store_id:
            return {"id": "", "status": "unconfigured"}
        try:
            vs = self._client.vector_stores.retrieve(self._vector_store_id)
            return {"id": vs.id, "status": str(vs.status)}
        except Exception as exc:
            return {"id": self._vector_store_id, "status": f"error: {exc}"}

