# Testing & Verification

## 1. Python Unit Tests (`ai-service/tests/`)

```bash
cd ai-service
.\.venv\Scripts\pytest.exe
```

Verified result: **18 / 18 passed** (`test_domain.py`, `test_scraper_and_markdown.py`, `test_openai_and_chat.py`, `test_gemini_and_fallback.py`), covering:
- Deterministic `ContentHash` SHA-256 validation & change detection.
- `IngestionJob` counter tracking and `PARTIAL_FAILED` state.
- `ZendeskScraperAdapter` pagination & deduplication (`httpx.MockTransport`).
- `BeautifulSoupMarkdownConverter` noise stripping, ATX headings, relative links, fenced code blocks, and empty-body errors.
- `IngestArticlesUseCase` delta sync (`ADDED`/`UPDATED`/`SKIPPED`/`FAILED`), superseded file cleanup, and failed-upload safety.
- Gemini `FileSearchStore` upload/poll, `GeminiResponseAdapter`, `local_retriever.py`, `PollinationsResponseAdapter`, and `FaultTolerantLLMAdapter` failover on `429`.
- Verbatim system prompt, `extract_citations` (dedup & max 3 cap), `estimate_chunk_count`, and `OpenAIResponseAdapter`.

## 2. Node.js Gateway (`backend/`) & React Frontend (`frontend/`)

```bash
cd backend && npm run typecheck && npm run build
cd frontend && npm run typecheck && npm run build
```
Verified result: **Both exited `0`** (TypeScript strict mode + Vite production build).

## 3. Live End-to-End Verification

- **Zendesk scrape + Gemini `FileSearchStore` upload:** `main.py` fetched **59 / 59** real articles (including 5 YouTube guides) and indexed **259 chunks** (`failed: 0`, exit `0`).
- **Chat Q&A (`"How do I add a YouTube video?"`):** Verified through `http://127.0.0.1:5173/api/v1/chat/...` returning 4 concise bullets + 3 unique `Article URL:` citations (`latencyMs: 1809`, via fallback `pollinations:openai` while Gemini store finished indexing).
- **Not yet verified locally:** Live PostgreSQL container (PostgreSQL & Docker Desktop not installed on this workstation; local JSON/in-memory fallbacks verified instead).
