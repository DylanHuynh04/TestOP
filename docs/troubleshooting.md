# Troubleshooting

## 1. PostgreSQL Connection Refused (`5432`)
**Symptom:** `/api/v1/health` reports `postgres: error` and `/internal/v1/health` reports `Connection refused`.
**Fix:** Start PostgreSQL (`docker compose up -d postgres` or local PG service), verify `DATABASE_URL` and `NODE_DATABASE_URL` in `.env`, then run `alembic upgrade head` in `ai-service/`.

## 2. OpenAI Vector Store Unconfigured or Chat Fails
**Symptom:** `Settings` shows `OpenAI API key present: Missing` or `POST /chat/ask` returns `502`.
**Fix:** Set `OPENAI_API_KEY` in `.env` and run `python ai-service/main.py` to create/populate the Vector Store. Copy the printed `vector_store_id` into `OPENAI_VECTOR_STORE_ID` in `.env` and restart `ai-service`.

## 3. YouTube Question Returns "Not Found"
**Symptom:** OptiBot cannot answer *"How do I add a YouTube video?"* after scraping only 35 recent articles.
**Fix:** Zendesk returns articles sorted by recency; the first 35 articles may not include the YouTube guide. Increase `ZENDESK_MAX_ARTICLES` in `.env` (e.g., `200` or higher) and re-run `main.py`.

## 4. `401 UNAUTHORIZED_SERVICE` Between Node.js and FastAPI
**Symptom:** Gateway requests to FastAPI fail with `401`.
**Fix:** Ensure `INTERNAL_SERVICE_TOKEN` matches in both `backend` and `ai-service` environments.

