from __future__ import annotations

import re

from bs4 import BeautifulSoup, Comment
from markdownify import MarkdownConverter as BaseMarkdownConverter

from app.domain.entities import RawArticle
from app.domain.exceptions import EmptyArticleBodyError

_NOISE_TAGS = ("script", "style", "nav", "header", "footer", "aside", "noscript", "form", "button")
_NOISE_SELECTORS = (
    ".ad",
    ".ads",
    ".advertisement",
    ".article-votes",
    ".article-share",
    ".article-subscribe",
    ".breadcrumbs",
)
_EXCESS_BLANKS_RE = re.compile(r"\n{3,}")


class _PreservingMarkdownConverter(BaseMarkdownConverter):
    """Preserves headings (ATX), relative links, and fenced code blocks."""

    def convert_pre(self, el, text, parent_tags=None):  # type: ignore[override]
        code_el = el.find("code")
        lang = ""
        if code_el and code_el.get("class"):
            for cls in code_el.get("class", []):
                if cls.startswith("language-"):
                    lang = cls.replace("language-", "", 1)
                    break
        code_text = el.get_text()
        return f"\n\n```{lang}\n{code_text.strip()}\n```\n\n"


class BeautifulSoupMarkdownConverter:
    """Cleans HTML noise and converts Zendesk article bodies to normalized Markdown."""

    def convert(self, raw: RawArticle) -> str:
        if not raw.body_html or not raw.body_html.strip():
            raise EmptyArticleBodyError(raw.external_id)

        soup = BeautifulSoup(raw.body_html, "html.parser")

        # Strip HTML comments
        for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
            comment.extract()

        # Strip irrelevant structural/ad/nav tags
        for tag in soup.find_all(_NOISE_TAGS):
            tag.decompose()

        for selector in _NOISE_SELECTORS:
            for el in soup.select(selector):
                el.decompose()

        body_md = _PreservingMarkdownConverter(
            heading_style="ATX",
            bullets="-",
            strip=["span"],
        ).convert_soup(soup)

        cleaned_body = _EXCESS_BLANKS_RE.sub("\n\n", body_md).strip()
        if not cleaned_body:
            raise EmptyArticleBodyError(raw.external_id)

        header = f"# {raw.title}\n\nArticle URL: {raw.source_url}\n\n"
        return header + cleaned_body + "\n"

