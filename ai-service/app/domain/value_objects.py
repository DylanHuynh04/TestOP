from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from enum import Enum

from app.domain.exceptions import InvalidContentHashError

_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")


class SyncStatus(str, Enum):
    PENDING = "PENDING"
    SYNCED = "SYNCED"
    FAILED = "FAILED"


class IngestionAction(str, Enum):
    ADDED = "ADDED"
    UPDATED = "UPDATED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"


class JobTriggerType(str, Enum):
    CRON = "CRON"
    MANUAL = "MANUAL"
    CLI = "CLI"


class JobStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL_FAILED = "PARTIAL_FAILED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class ContentHash:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().lower()
        if not _SHA256_RE.match(normalized):
            raise InvalidContentHashError(self.value)
        object.__setattr__(self, "value", normalized)

    @classmethod
    def from_text(cls, text: str) -> "ContentHash":
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return cls(digest)

    def matches(self, other: "ContentHash | str | None") -> bool:
        if other is None:
            return False
        other_val = other.value if isinstance(other, ContentHash) else other.strip().lower()
        return self.value == other_val


@dataclass(frozen=True)
class Citation:
    title: str
    url: str

