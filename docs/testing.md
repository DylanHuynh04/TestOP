# Testing & Verification

## 1. Python Unit Tests (`ai-service/tests/`)

Run:
```bash
cd ai-service
.\.venv\Scripts\pytest.exe
```

Verified result: **14 / 14 passed** (`test_domain.py`, `test_scraper_and_markdown.py`, `test_openai_and_chat.py`), covering:
- Deterministic `ContentHash` SHA-256 validation & change detection.
- `IngestionJob` counter tracking and `PARTIAL_FAILED` state.
- `ZendeskScraperAdapter` pagination & deduplication (`httpx.MockTransport`).
- `BeautifulSoupMarkdownConverter` noise stripping, ATX headings, relative links, fenced code blocks, and empty-body errors.
- `IngestArticlesUseCase` delta sync (`ADDED`/`UPDATED`/`SKIPPED`/`FAILED`), superseded file cleanup, and failed-upload safety.
- Verbatim `OPTIBOT_SYSTEM_PROMPT`, `extract_citations` (dedup & max 3 cap), `estimate_chunk_count`, and `OpenAIResponseAdapter` (`file_search` tool).

## 2. Node.js Gateway (`backend/`)

```bash
cd backend
npm run typecheck
npm run build
```
Verified result: **Exited `0`** (TypeScript strict mode).

## 3. React Frontend (`frontend/`)

```bash
cd frontend
npm run typecheck
npm run build
```
Verified result: **Exited `0`** (`vite build` produced `dist/`).

## 4. Live Scrape & CLI Smoke Test

- `ai-service/scripts/verify_scrape.py`: fetched and saved **35 / 35** real articles from the configured Zendesk Help Center into `ai-service/data/articles/`.
- `ai-service/main.py`: ran in `local-json` scrape-only mode (`added: 35`) and exited **`0`**.
- **Not yet verified locally:** Live OpenAI Vector Store upload and live PostgreSQL integration (requires `.env` with `OPENAI_API_KEY` and a running PostgreSQL instance).

