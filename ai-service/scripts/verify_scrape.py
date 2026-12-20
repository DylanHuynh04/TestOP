from __future__ import annotations

from pathlib import Path

from app.domain.exceptions import EmptyArticleBodyError
from app.infrastructure.markdown.converter import BeautifulSoupMarkdownConverter
from app.infrastructure.zendesk.scraper import ZendeskScraperAdapter


def main() -> None:
    scraper = ZendeskScraperAdapter()
    converter = BeautifulSoupMarkdownConverter()
    articles = scraper.fetch_articles(max_articles=35)

    out_dir = Path("data/articles")
    out_dir.mkdir(parents=True, exist_ok=True)

    saved = 0
    skipped = 0
    youtube_matches: list[str] = []

    for raw in articles:
        try:
            markdown = converter.convert(raw)
        except EmptyArticleBodyError:
            skipped += 1
            continue

        (out_dir / f"{raw.slug}.md").write_text(markdown, encoding="utf-8")
        saved += 1
        if "youtube" in raw.title.lower():
            youtube_matches.append(raw.slug)

    print(f"Fetched={len(articles)} Saved={saved} Skipped={skipped} YouTubeMatches={youtube_matches}")


if __name__ == "__main__":
    main()

