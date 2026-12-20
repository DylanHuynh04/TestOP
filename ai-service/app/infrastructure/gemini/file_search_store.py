from __future__ import annotations

import os
import tempfile
import time
from typing import Any, Optional

from google import genai

from app.application.ports import VectorUploadResult
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.logging import get_logger
from app.infrastructure.openai.vector_store import estimate_chunk_count

logger = get_logger(__name__)


class GeminiFileSearchStoreAdapter:
    """Manages programmatic file upload and indexing in a Google Gemini FileSearchStore."""

    def __init__(
        self,
        api_key: str,
        store_name: str = "",
        store_display_name: str = "optibot-kb-store",
        client: Optional[Any] = None,
    ) -> None:
        if not api_key and client is None:
            raise ExternalServiceError("GEMINI", "GEMINI_API_KEY is not configured.")
        self._client = client or genai.Client(api_key=api_key)
        self._store_name = store_name.strip()
        self._store_display_name = store_display_name

    @property
    def vector_store_id(self) -> str:
        return self._store_name

    def ensure_vector_store(self) -> str:
        if self._store_name:
            return self._store_name
        try:
            store = self._client.file_search_stores.create(
                config={"display_name": self._store_display_name}
            )
            self._store_name = store.name
            logger.info(
                "Created Gemini FileSearchStore",
                extra={
                    "extra_fields": {
                        "store_name": store.name,
                        "display_name": self._store_display_name,
                    }
                },
            )
            return store.name
        except Exception as exc:
            raise ExternalServiceError("GEMINI", f"Failed to create FileSearchStore: {exc}") from exc

    def upload_markdown(
        self,
        filename: str,
        content: str,
        attributes: Optional[dict[str, str]] = None,
    ) -> VectorUploadResult:
        store_name = self.ensure_vector_store()
        tmp_path: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".md",
                delete=False,
            ) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            operation = self._client.file_search_stores.upload_to_file_search_store(
                file=tmp_path,
                file_search_store_name=store_name,
                config={"display_name": filename, "mime_type": "text/markdown"},
            )

            deadline = time.monotonic() + 120.0
            while not getattr(operation, "done", False):
                if time.monotonic() > deadline:
                    raise TimeoutError(f"Timed out indexing {filename} into Gemini FileSearchStore.")
                time.sleep(2.0)
                operation = self._client.operations.get(operation)

            op_error = getattr(operation, "error", None)
            if op_error:
                raise RuntimeError(f"Gemini FileSearch indexing error: {op_error}")

            resp = getattr(operation, "response", None)
            doc_name = getattr(resp, "document_name", None) or getattr(operation, "name", None) or filename
            chunk_count = estimate_chunk_count(content, max_chunk_tokens=800, overlap_tokens=200)

            logger.info(
                "Uploaded and indexed markdown file in Gemini FileSearchStore",
                extra={
                    "extra_fields": {
                        "store_name": store_name,
                        "document_name": doc_name,
                        "filename": filename,
                        "estimated_chunks": chunk_count,
                    }
                },
            )
            return VectorUploadResult(
                vector_store_id=store_name,
                openai_file_id=str(doc_name),
                status="completed",
                chunk_count=chunk_count,
            )
        except ExternalServiceError:
            raise
        except Exception as exc:
            raise ExternalServiceError("GEMINI", f"Failed to upload/index {filename}: {exc}") from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def delete_file(self, openai_file_id: str) -> None:
        if not openai_file_id:
            return
        try:
            self._client.file_search_stores.documents.delete(
                name=openai_file_id,
                config={"force": True},
            )
        except Exception as exc:
            logger.warning(
                "Could not delete superseded Gemini FileSearch document",
                extra={"extra_fields": {"document_name": openai_file_id, "error": str(exc)}},
            )

    def get_status(self) -> dict[str, str]:
        if not self._store_name:
            return {"id": "", "status": "unconfigured"}
        try:
            store = self._client.file_search_stores.get(name=self._store_name)
            active = getattr(store, "active_documents_count", None)
            return {
                "id": store.name,
                "status": "configured",
                "activeDocuments": str(active) if active is not None else "unknown",
            }
        except Exception as exc:
            return {"id": self._store_name, "status": f"error: {exc}"}

