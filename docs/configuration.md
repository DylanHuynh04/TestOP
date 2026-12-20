# Configuration & Security

All environment variables are documented in `.env.sample`. Never commit `.env` or hardcode secrets.

## Environment Variables

| Variable | Service | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `ai-service` | SQLAlchemy (`postgresql+psycopg://...`) connection string |
| `NODE_DATABASE_URL` | `backend` | `pg` pool connection string |
| `INTERNAL_SERVICE_TOKEN` | `backend` & `ai-service` | Shared secret for `X-Service-Token` header |
| `OPENAI_API_KEY` (or `API_KEY`) | `ai-service` / `main.py` | OpenAI Files, Vector Store, and Responses API key |
| `OPENAI_MODEL` | `ai-service` | Model used in `responses.create` (default `gpt-4o-mini`) |
| `OPENAI_VECTOR_STORE_ID` | `ai-service` | Existing Vector Store ID (auto-created if empty) |
| `OPENAI_VECTOR_STORE_NAME` | `ai-service` | Name when creating a new Vector Store (`optibot-kb-store`) |
| `OPENAI_CHUNK_MAX_TOKENS` | `ai-service` | Static chunk size (`800`) |
| `OPENAI_CHUNK_OVERLAP_TOKENS` | `ai-service` | Static chunk overlap (`200`) |
| `ZENDESK_BASE_URL` | `ai-service` | Help center base URL (`https://support.example.com`) |
| `ZENDESK_LOCALE` | `ai-service` | Help center locale (`en-us`) |
| `ZENDESK_MAX_ARTICLES` | `ai-service` | Max articles per sync run (`50` default) |
| `BACKEND_PORT` | `backend` | Gateway port (`4000`) |
| `AI_SERVICE_BASE_URL` | `backend` | Internal FastAPI base URL (`http://localhost:8000`) |
| `FRONTEND_ORIGIN` | `backend` | Allowed CORS origin (`http://localhost:5173`) |
| `VITE_API_BASE_URL` | `frontend` | Gateway API base URL (`http://localhost:4000/api/v1`) |

## Security Rules
- `frontend/` never receives `OPENAI_API_KEY`, `INTERNAL_SERVICE_TOKEN`, or database credentials.
- `ai-service/app/presentation/dependencies.py` verifies `X-Service-Token` using constant-time `hmac.compare_digest`.
- `SettingsPage.tsx` displays only boolean `openaiKeyConfigured` and non-sensitive Vector Store IDs.

