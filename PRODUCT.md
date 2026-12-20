# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Primary:** Support engineers, knowledge-base administrators, and technical evaluators operating an OptiBot-style AI customer-support knowledge console.
- **Situation:** Monitoring daily synchronization from the configured Zendesk Help Center (`ZENDESK_BASE_URL`), inspecting ingested articles, testing grounded Q&A with mandatory `Article URL:` citations, and verifying backend/AI service health.

## Product Purpose

Beacon RAG Console turns Zendesk Help Center articles into a versioned, SHA-256-tracked Markdown knowledge base synced to a Vector Store, and exposes a grounded support chat alongside operational diagnostics.

## Positioning

Unlike a generic chatbot demo, every answer is strictly grounded in synced Zendesk Help Center Markdown with canonical `Article URL:` citations (max 3 per reply, max 5 bullet points), backed by an idempotent two-phase delta-sync pipeline that never marks a failed upload as synced.

## Operating Context

- Fullstack monorepo in `E:\Op`: React + TypeScript + Vite + Tailwind (`frontend/`), Node.js + Express + Zod gateway (`backend/`), Python FastAPI + SQLAlchemy + Alembic (`ai-service/`), PostgreSQL with isolated `app` and `ingestion` schemas.
- Daily automation runs via `ai-service/main.py` (root `Dockerfile`, Railway Cron, and GitHub Actions workflow).
- Evaluators and admins move between five operational views: Dashboard, AI Chat, Knowledge Base, Ingestion Monitor, and Settings.

## Capabilities and Constraints

- **Confirmed pages & APIs:**
  - Dashboard (`GET /api/v1/dashboard/summary`, `GET /api/v1/health`)
  - AI Chat (`POST/GET /api/v1/chat/conversations`, `GET/POST /api/v1/chat/conversations/:id/messages`)
  - Knowledge Base (`GET /api/v1/knowledge/articles` with `q`, `status`, `page`, `pageSize`)
  - Ingestion Monitor (`GET /api/v1/ingestion/jobs`, `GET /api/v1/ingestion/jobs/:id`, `POST /api/v1/ingestion/jobs/run`)
  - Settings & Health (`GET /api/v1/health`)
- **Security constraint:** React never accesses PostgreSQL, `OPENAI_API_KEY`, or private FastAPI credentials directly; all traffic routes through the Node.js gateway.
- **Truthfulness constraint:** Never display fabricated articles, fake citations, fake green service health checks, or mock job runs in production UI.
- **Known API gap (documented):** `GET /api/v1/knowledge/articles/:id` (inline Markdown body preview) and streaming chat SSE are not yet exposed by the backend; UI shows available real metadata and links to the original Help Center URL.
- **No user authentication:** Intentionally omitted for MVP scope; do not invent user profiles or account controls.

## Brand Commitments

- **Product name:** OptiBot Console (under neutral repository name `beacon-rag-stack`).
- **Voice:** Helpful, factual, concise, operational—never hyperbolic or marketing-heavy.
- **Binding system prompt:** Verbatim OptiBot support prompt preserved in `ai-service/app/infrastructure/openai/responses.py`.

## Evidence on Hand

- 35+ real scraped & normalized Markdown articles in `ai-service/data/articles/`.
- 14 passing Python unit tests (`ai-service/tests/`).
- Verified TypeScript builds for both `backend/` and `frontend/`.
- Absent: live `OPENAI_API_KEY` in local `.env` (not yet populated), live screenshot (`docs/screenshots/youtube-citation-check.png`), and public daily job log link.

## Product Principles

1. **Operational honesty over cosmetics:** Surface real service states (`ok`, `degraded`, `error`, `unconfigured`) and exact counts; never mask failures or missing data.
2. **Citations as first-class evidence:** Make every `Article URL:` citation easy to scan, verify, and open directly from chat responses.
3. **Calm density for daily operators:** Prioritize clear typography, alignment, hairline rules, and scanability over decorative gradients or nested card chrome.
4. **Accessible, keyboard-first workflows:** Every interactive control works cleanly via keyboard and screen readers with visible focus states and WCAG 2.2 AA contrast.

## Accessibility & Inclusion

- Target **WCAG 2.2 AA**: ≥4.5:1 contrast for body/placeholder text, ≥3:1 for large text, semantic HTML landmarks, labeled inputs, keyboard-navigable dialogs/drawers, visible focus rings, and `prefers-reduced-motion` support.

