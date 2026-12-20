# API Reference

## 1. Public Gateway API (`backend/` — `/api/v1`)

Validated with **Zod** (`backend/src/modules/*/presentation/*.routes.ts`).

| Method | Path | Description | Response |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Aggregate health for Node, PostgreSQL, FastAPI, Vector Store | `200` JSON (`status: "ok" \| "degraded"`) |
| `GET` | `/api/v1/dashboard/summary` | Total articles, indexed docs, last job counts, system status | `200` JSON |
| `POST` | `/api/v1/chat/conversations` | Create a conversation (`{ title? }`) | `201` `Conversation` |
| `GET` | `/api/v1/chat/conversations` | List conversations (`?limit=20`) | `200` `{ items }` |
| `GET` | `/api/v1/chat/conversations/:id/messages` | List messages in chronological order | `200` `{ items }` |
| `POST` | `/api/v1/chat/conversations/:id/messages` | Persist user question, call FastAPI RAG, persist assistant reply | `201` `{ userMessage, assistantMessage }` |
| `GET` | `/api/v1/knowledge/articles` | Paginated article search (`?q=&status=&page=1&pageSize=20`) | `200` `{ items, total, page, pageSize }` |
| `GET` | `/api/v1/ingestion/jobs` | Recent ingestion runs (`?limit=20`) | `200` `{ items }` |
| `GET` | `/api/v1/ingestion/jobs/:id` | Single job + per-article `logs` | `200` `{ job, logs }` |
| `POST` | `/api/v1/ingestion/jobs/run` | Trigger background delta sync | `202` `{ status, message }` |

## 2. Internal AI Service API (`ai-service/` — `/internal/v1`)

Protected by `verify_service_token` (`X-Service-Token` header) except `/internal/v1/health`.

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/internal/v1/health` | `app/presentation/api/health.py` |
| `POST` | `/internal/v1/chat/ask` | `app/presentation/api/chat.py` |
| `GET` | `/internal/v1/articles` | `app/presentation/api/knowledge.py` (reads Postgres, falls back to `.sync_state.json`) |
| `GET` | `/internal/v1/ingestion/jobs` | `app/presentation/api/ingestion.py` (reads Postgres, falls back to `.sync_jobs.json`) |
| `GET` | `/internal/v1/ingestion/jobs/{job_id}` | `app/presentation/api/ingestion.py` |
| `POST` | `/internal/v1/ingestion/run` | `app/presentation/api/ingestion.py` |

## 3. Standard Error Format

```json
{
  "error": {
    "code": "UPSTREAM_AI_ERROR",
    "message": "Human-readable error description",
    "requestId": "req_a1b2c3d4e5f6"
  }
}
```
