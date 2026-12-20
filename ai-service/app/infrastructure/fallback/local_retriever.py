from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "how", "can", "you", "your", "from", "into",
        "that", "this", "are", "was", "were", "have", "has", "what", "when", "where",
    }
)


@dataclass(frozen=True)
class RetrievedArticle:
    slug: str
    content: str
    score: int


def retrieve_relevant_markdown(
    question: str,
    articles_dir: str = "./data/articles",
    top_k: int = 3,
    max_chars_per_doc: int = 3500,
) -> list[RetrievedArticle]:
    """Lightweight keyword-overlap retriever over local <slug>.md files for fallback LLMs."""
    root = Path(articles_dir)
    if not root.exists():
        return []

    q_tokens = {t for t in _TOKEN_RE.findall(question.lower()) if t not in _STOPWORDS}
    if not q_tokens:
        return []

    scored: list[RetrievedArticle] = []
    for path in root.glob("*.md"):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        lower = text.lower()
        title_line = lower.splitlines()[0] if lower else ""
        score = sum(3 if tok in title_line else 1 for tok in q_tokens if tok in lower)
        if score > 0:
            scored.append(
                RetrievedArticle(
                    slug=path.stem,
                    content=text[:max_chars_per_doc],
                    score=score,
                )
            )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]

