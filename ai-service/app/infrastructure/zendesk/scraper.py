from __future__ import annotations

import re
import time
from datetime import datetime
from typing import Any, Optional

import httpx

from app.domain.entities import RawArticle
from app.domain.exceptions import ExternalServiceError
from app.infrastructure.logging import get_logger

logger = get_logger(__name__)

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str, external_id: Optional[int] = None) -> str:
    base = _NON_ALNUM_RE.sub("-", text.lower()).strip("-")
    base = base[:72].strip("-") or "article"
    return f"{base}-{external_id}" if external_id is not None else base


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


class ZendeskScraperAdapter:
    """Fetches published articles from Zendesk Help Center API with pagination and retries."""

    def __init__(
        self,
        base_url: str = "https://support.optisigns.com",
        locale: str = "en-us",
        timeout_seconds: int = 30,
        max_retries: int = 3,
        extra_queries: Optional[list[str]] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._locale = locale
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._extra_queries = extra_queries or []
        self._transport = transport

    def _get_json(self, client: httpx.Client, url: str) -> dict[str, Any]:
        last_error: Optional[Exception] = None
        for attempt in range(1, self._max_retries + 1):
            try:
                response = client.get(url)
                if response.status_code == 429 or response.status_code >= 500:
                    retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                    logger.warning(
                        "Zendesk rate limit or server error; retrying",
                        extra={
                            "extra_fields": {
                                "status_code": response.status_code,
                                "attempt": attempt,
                                "retry_after_s": retry_after,
                            }
                        },
                    )
                    time.sleep(min(retry_after, 10.0))
                    continue
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < self._max_retries:
                    time.sleep(min(1.5 ** attempt, 5.0))
        raise ExternalServiceError("ZENDESK", f"Failed to fetch {url}: {last_error}")

    def fetch_articles(self, max_articles: int = 50) -> list[RawArticle]:
        next_url: Optional[str] = (
            f"{self._base_url}/api/v2/help_center/{self._locale}/articles.json?per_page=100"
        )
        seen_ids: set[int] = set()
        results: list[RawArticle] = []

        headers = {"User-Agent": "BeaconRAGBot/0.1 (+https://github.com/beacon-rag-stack)"}
        with httpx.Client(
            timeout=self._timeout,
            headers=headers,
            follow_redirects=True,
            transport=self._transport,
        ) as client:
            while next_url and len(results) < max_articles:
                payload = self._get_json(client, next_url)
                articles = payload.get("articles") or []

                for item in articles:
                    if len(results) >= max_articles:
                        break
                    if item.get("draft"):
                        continue

                    external_id = item.get("id")
                    if external_id is None or external_id in seen_ids:
                        continue
                    seen_ids.add(int(external_id))

                    title = (item.get("title") or "").strip() or f"Article {external_id}"
                    source_url = (item.get("html_url") or "").strip()
                    if not source_url:
                        source_url = f"{self._base_url}/hc/{self._locale}/articles/{external_id}"

                    body_html = item.get("body") or ""
                    results.append(
                        RawArticle(
                            external_id=int(external_id),
                            title=title,
                            slug=slugify(title, int(external_id)),
                            source_url=source_url,
                            body_html=body_html,
                            locale=item.get("locale") or self._locale,
                            source_updated_at=_parse_iso_datetime(item.get("updated_at")),
                        )
                    )

                next_url = payload.get("next_page")

            # Fetch targeted search queries (e.g. "youtube") so small max_articles still covers key topics
            for query in self._extra_queries:
                search_url = (
                    f"{self._base_url}/api/v2/help_center/articles/search.json"
                    f"?query={query}&locale={self._locale}&per_page=10"
                )
                try:
                    payload = self._get_json(client, search_url)
                except ExternalServiceError:
                    continue
                for item in payload.get("results") or []:
                    if item.get("draft"):
                        continue
                    external_id = item.get("id")
                    if external_id is None or int(external_id) in seen_ids:
                        continue
                    seen_ids.add(int(external_id))
                    title = (item.get("title") or "").strip() or f"Article {external_id}"
                    source_url = (item.get("html_url") or "").strip() or (
                        f"{self._base_url}/hc/{self._locale}/articles/{external_id}"
                    )
                    results.append(
                        RawArticle(
                            external_id=int(external_id),
                            title=title,
                            slug=slugify(title, int(external_id)),
                            source_url=source_url,
                            body_html=item.get("body") or "",
                            locale=item.get("locale") or self._locale,
                            source_updated_at=_parse_iso_datetime(item.get("updated_at")),
                        )
                    )

        logger.info(
            "Fetched Zendesk articles",
            extra={"extra_fields": {"count": len(results), "max_articles": max_articles}},
        )
        return results

