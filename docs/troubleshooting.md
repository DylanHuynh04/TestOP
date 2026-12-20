# Troubleshooting

## 1. PostgreSQL Unreachable (`5432`) / FastAPI `Degraded`
**Symptom:** Dashboard shows `PostgreSQL: Unreachable` and `FastAPI AI Service: Degraded`.
**Cause:** No PostgreSQL instance is running on port `5432`. The app still serves Knowledge Base (`.sync_state.json`), Ingestion Monitor (`.sync_jobs.json`), and Chat (in-memory fallback).
**Fix:** Start PostgreSQL (`docker compose up -d postgres` or a free Neon/Supabase URL in `.env`), then run `alembic upgrade head` in `ai-service/`.

## 2. Gemini Upload Fails With `Unknown mime type`
**Symptom:** Uploading temporary `.md` files to Gemini `FileSearchStore` fails.
**Fix:** Already resolved in `ai-service/app/infrastructure/gemini/file_search_store.py` by passing `mime_type="text/markdown"`.

## 3. Chat Returns `Failed to send message` After Editing `.env`
**Symptom:** Updating `GEMINI_API_KEY` or `GEMINI_FILE_SEARCH_STORE` has no effect.
**Fix:** Restart `uvicorn` so `get_settings()` (cached via `@lru_cache`) reloads `.env`.

## 4. YouTube Question Returns "Not Found"
**Symptom:** First 35–50 recent Zendesk articles do not contain the YouTube guide.
**Fix:** Keep `ZENDESK_EXTRA_QUERIES=youtube` in `.env` (already enabled by default in `.env.sample`) and re-run `main.py`.

## 5. `401 UNAUTHORIZED_SERVICE` Between Node.js and FastAPI
**Symptom:** Gateway requests to FastAPI fail with `401`.
**Fix:** Ensure `INTERNAL_SERVICE_TOKEN` matches in both `backend` and `ai-service` environments.
