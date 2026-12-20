from __future__ import annotations


class DomainException(Exception):
    """Base exception for all domain rule violations."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class InvalidContentHashError(DomainException):
    def __init__(self, value: str) -> None:
        super().__init__(
            message=f"Invalid SHA-256 content hash: {value!r}",
            code="INVALID_CONTENT_HASH",
        )


class EmptyArticleBodyError(DomainException):
    def __init__(self, external_id: int) -> None:
        super().__init__(
            message=f"Article {external_id} has an empty body and cannot be indexed.",
            code="EMPTY_ARTICLE_BODY",
        )


class ExternalServiceError(DomainException):
    def __init__(self, service: str, message: str) -> None:
        super().__init__(
            message=f"{service} error: {message}",
            code=f"UPSTREAM_{service.upper()}_ERROR",
        )

