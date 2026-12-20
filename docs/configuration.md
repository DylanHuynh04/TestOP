# Configuration & Security

All environment variables are documented in `.env.sample`. Never commit `.env` or hardcode secrets.

## Environment Variables

| Variable | Service | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `ai-service` | SQLAlchemy (`postgresql+psycopg://...`) connection string |
| `NODE_DATABASE_URL` | `backend` | `pg` pool connection string |
| `INTERNAL_SERVICE_TOKEN` | `backend` & `ai-service` | Shared secret for `X-Service-Token` header |
| `AI_PROVIDER` | `ai-service` | Provider selection: `auto` \| `gemini` \| `openai` |
| `GEMINI_API_KEY` | `ai-service` / `main.py` | Google AI Studio API key (free tier primary) |
| `GEMINI_MODEL` | `ai-service` | Primary Gemini model (`gemini-2.0-flash`) |
| `GEMINI_FALLBACK_MODEL` | `ai-service` | Secondary Gemini model (`gemini-2.5-flash`) |
| `GEMINI_FILE_SEARCH_STORE` | `ai-service` | Gemini `FileSearchStore` resource name (auto-created if empty) |
| `GEMINI_STORE_DISPLAY_NAME` | `ai-service` | Display name for new Gemini store |
| `POLLINATIONS_API_KEY` | `ai-service` | Optional fallback key for Pollinations.ai Text API |
| `POLLINATIONS_BASE_URL` | `ai-service` | OpenAI-compatible base URL (`https://gen.pollinations.ai/v1`) |
| `POLLINATIONS_MODEL` | `ai-service` | Pollinations model name (`openai`) |
| `OPENAI_API_KEY` (or `API_KEY`) | `ai-service` / `main.py` | Optional OpenAI key (also fallback 3) |
| `OPENAI_MODEL` | `ai-service` | Model used in `responses.create` (default `gpt-4o-mini`) |
| `OPENAI_VECTOR_STORE_ID` | `ai-service` | Existing OpenAI Vector Store ID |
| `OPENAI_CHUNK_MAX_TOKENS` | `ai-service` | Static chunk size (`800`) |
| `OPENAI_CHUNK_OVERLAP_TOKENS` | `ai-service` | Static chunk overlap (`200`) |
| `ZENDESK_BASE_URL` | `ai-service` | Help center base URL (`https://support.example.com`) |
| `ZENDESK_LOCALE` | `ai-service` | Help center locale (`en-us`) |
| `ZENDESK_MAX_ARTICLES` | `ai-service` | Max recent articles per sync run (`50` default) |
| `ZENDESK_EXTRA_QUERIES` | `ai-service` | Comma-separated Zendesk search queries (e.g., `youtube`) |
| `BACKEND_PORT` | `backend` | Gateway port (`4000`) |
| `AI_SERVICE_BASE_URL` | `backend` | Internal FastAPI base URL (`http://localhost:8000`) |
| `FRONTEND_ORIGIN` | `backend` | Allowed CORS origin (`http://localhost:5173`) |
| `VITE_API_BASE_URL` | `frontend` | Gateway API base URL (defaults to `/api/v1` via Vite proxy) |

## Security Rules
- `frontend/` never receives API keys, `INTERNAL_SERVICE_TOKEN`, or database credentials.
- `ai-service/app/presentation/dependencies.py` verifies `X-Service-Token` using constant-time `hmac.compare_digest`.
- `provider_factory.py` ignores placeholder key prefixes (`sk-your-`, `your_`, `change_me`).
- `SettingsPage.tsx` displays only boolean key-presence status and non-sensitive Vector Store IDs.
