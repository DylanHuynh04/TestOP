# Beacon RAG Stack — Grounded AI Support & Delta-Sync Engine

A production-minded **Retrieval-Augmented Generation (RAG)** customer support platform and automated daily knowledge-base synchronization pipeline built with **Hexagonal Architecture (Ports & Adapters)**.

The system scrapes Zendesk Help Center articles, normalizes HTML into clean Markdown, detects content changes via **SHA-256**, synchronizes deltas into a managed Vector Store (**Google Gemini `FileSearchStore`** or **OpenAI Vector Store**), and serves grounded answers with `Article URL:` citations through a **Fault-Tolerant AI Chain**.

---

## Key Capabilities

- **Idempotent Scraping & Normalization:** Paginated Zendesk Help Center ingestion (`ZendeskScraperAdapter`), HTML noise removal (`BeautifulSoupMarkdownConverter`), preserving ATX headings, relative links, code blocks, and canonical `Article URL:` headers.
- **SHA-256 Delta Synchronization:** Two-phase sync (`PENDING` → `SYNCED` / `FAILED`) ensures failed uploads are never falsely marked synced and are automatically retried on the next run.
- **Fault-Tolerant AI Chain:** `Gemini 2.0 Flash` (`FileSearchStore`) → `Gemini 2.5 Flash` → `Pollinations.ai Text API` (with local Markdown retrieval) → `OpenAI Responses API` (`file_search`).
- **Strict Grounding & Citations:** Enforces verbatim support instructions (concise, max 5 bullet points, up to 3 clickable `Article URL:` citations).
- **Operations Console:** 5-page React + TypeScript + Tailwind dashboard (`Dashboard`, `AI Chat`, `Knowledge Base`, `Ingestion Monitor`, `Settings`).
- **Daily Automation:** Root `Dockerfile` (`main.py` runs once and exits `0`), Docker Compose, Railway Cron, and GitHub Actions (`06:00 UTC`).

---

## 1. End-to-End BPMN Process Diagram

```mermaid
flowchart LR
    subgraph Lane_Trigger["Scheduler / User"]
        S1(("Start: Daily Cron / CLI"))
        U1(("Start: User Question"))
        U2["View Answer & Article URLs"]
        E2((("End")))
    end

    subgraph Lane_Gateway["React UI & Node.js Gateway"]
        GW1["Validate & Persist User Message"]
        GW2["Persist Assistant Reply & Citations"]
    end

    subgraph Lane_AI["FastAPI AI Service"]
        A1["Fetch Zendesk Articles"]
        A2["Clean HTML & Convert to Markdown"]
        A3["Compute SHA-256 Hash"]
        G1{"New or Hash Changed?"}
        A4["Skip Unchanged Article"]
        A5["Log Job Summary & Exit 0"]
        E1((("End")))
        A6["Fault-Tolerant RAG Orchestrator"]
        A7["Extract up to 3 Article URLs"]
    end

    subgraph Lane_Data["PostgreSQL & Vector Store"]
        D1[("Upsert PENDING + article_versions")]
        D2["Upload & Poll Vector Store"]
        D3[("Mark SYNCED or FAILED")]
        D4[("Retrieve Grounded Chunks")]
    end

    S1 --> A1 --> A2 --> A3 --> G1
    G1 -->|"No (Same SHA-256 & SYNCED)"| A4 --> A5 --> E1
    G1 -->|"Yes (ADDED / UPDATED / FAILED)"| D1 --> D2 --> D3 --> A5

    U1 --> GW1 --> A6 --> D4 --> A6 --> A7 --> GW2 --> U2 --> E2
```

---

## 2. Hexagonal Architecture (Ports & Adapters)

Dependencies point **inward only**. Domain entities and business rules have zero dependencies on FastAPI, SQLAlchemy, Express, or AI SDKs.

```mermaid
flowchart TD
    PRES["Presentation Layer<br/>FastAPI Routers (/internal/v1) · Express Routes + Zod (/api/v1)"]
    INFRA["Infrastructure Layer (Adapters)<br/>SQLAlchemy · pg Pool · Gemini SDK · OpenAI SDK · Pollinations · Zendesk · BS4"]
    APP["Application Layer (Use Cases)<br/>IngestArticlesUseCase · AnswerQuestionUseCase · CheckHealthUseCase"]
    PORTS["Ports (Interfaces)<br/>ArticleRepository · IngestionJobRepository · ScraperPort · VectorStorePort · LLMPort"]
    DOM["Domain Layer<br/>Article · IngestionJob · ContentHash (SHA-256) · Citation · DomainException"]

    PRES --> APP
    INFRA --> PORTS
    APP --> PORTS
    APP --> DOM
    PORTS --> DOM
```

---

## 3. System Architecture & Service Boundaries

```mermaid
flowchart TB
    U["User Browser"] --> FE["React + TypeScript + Vite + Tailwind (frontend/)"]
    FE -->|"REST JSON (/api/v1)"| GW["Node.js + Express + Zod Gateway (backend/)"]
    GW -->|"Owns app.* schema"| DB_APP[("PostgreSQL: app.conversations, app.messages")]
    GW -->|"Internal HTTP (X-Service-Token)"| AI["Python FastAPI AI Service (ai-service/)"]

    AI -->|"Owns ingestion.* schema"| DB_ING[("PostgreSQL: ingestion.articles, versions, jobs, logs")]
    AI -->|"Writes <slug>.md"| FS["Local / Volume Markdown Store (ai-service/data/articles/)"]
    AI -->|"Primary"| GEM["Google Gemini 2.0/2.5 Flash + FileSearchStore"]
    AI -->|"Fallback 2"| POL["Pollinations.ai Text API + Local Retriever"]
    AI -->|"Optional / Fallback 3"| OAI["OpenAI Responses API + Vector Store"]
```

---

## 4. RAG Question-Answering Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant GW as Node.js Gateway
    participant AI as FastAPI AI Service
    participant LLM as Gemini / Pollinations / OpenAI
    participant VS as Vector Store / Local MD

    User->>UI: Ask question (e.g. "How do I add a YouTube video?")
    UI->>GW: POST /api/v1/chat/conversations/:id/messages
    GW->>AI: POST /internal/v1/chat/ask (X-Service-Token)
    AI->>LLM: Grounded prompt + file_search tool
    LLM->>VS: Retrieve top matching chunks
    VS-->>LLM: Relevant Markdown excerpts + Article URLs
    LLM-->>AI: Grounded answer (<= 5 bullets)
    AI->>AI: Extract & deduplicate up to 3 Article URLs
    AI-->>GW: Answer, citations, model, usage, latencyMs
    GW-->>UI: Persist & return assistant message
    UI-->>User: Render Markdown + clickable Article URL citations
```

---

## 5. Ingestion Job Lifecycle

```mermaid
stateDiagram-v2
    [*] --> RUNNING
    RUNNING --> COMPLETED: All articles ADDED/UPDATED/SKIPPED
    RUNNING --> PARTIAL_FAILED: >= 1 article FAILED (safe retry on next run)
    RUNNING --> FAILED: Fatal scraper or store initialization error
    COMPLETED --> [*]
    PARTIAL_FAILED --> [*]
    FAILED --> [*]
```

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router |
| **API Gateway** | Node.js 22+, TypeScript, Express, Zod, `pg` |
| **AI & Ingestion** | Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, `httpx`, BeautifulSoup4, Markdownify |
| **AI Providers** | Google GenAI (`FileSearchStore`, `gemini-2.0-flash`), Pollinations.ai Text API, OpenAI Responses API |
| **Database** | PostgreSQL 16 (isolated `app` and `ingestion` schemas) |
| **Infrastructure** | Docker, Docker Compose, Railway Cron, GitHub Actions |

---

## Project Structure

```text
.
├── frontend/                  # React + Vite + Tailwind operations console
├── backend/                   # Node.js TypeScript API Gateway (owns app.* schema)
├── ai-service/                # FastAPI Hexagonal AI & ingestion service (owns ingestion.* schema)
│   ├── app/                   # domain/, application/, infrastructure/, presentation/
│   ├── alembic/               # Database migrations for ingestion.*
│   ├── data/articles/         # Normalized <slug>.md artifacts
│   ├── tests/                 # Pytest unit test suite
│   └── main.py                # Standalone daily sync CLI (exits 0)
├── database/                  # PostgreSQL schema initialization & app.* migrations
├── deployment/                # Railway Cron configuration (railway.toml)
├── docs/                      # Architecture, API, DB, deployment, testing & video script
├── Dockerfile                 # One-shot daily sync container (exits 0)
├── docker-compose.yml         # Fullstack local stack
├── PRODUCT.md                 # Product truth & constraints
└── DESIGN.md                  # Design tokens & UI rules
```

---

## Getting Started

### 1. Environment Configuration

```bash
cp .env.sample .env
# Set GEMINI_API_KEY (free via Google AI Studio) or OPENAI_API_KEY
# Optional fallback: POLLINATIONS_API_KEY
```

### 2. Run One-Shot Daily Job (Docker — exits `0`)

```bash
docker build -t beacon-daily-sync .
docker run --rm -e API_KEY=your-api-key-here beacon-daily-sync
```

### 3. Run Fullstack Stack (Docker Compose)

```bash
docker compose up --build
# Frontend: http://localhost:5173
# Backend:  http://localhost:4000/api/v1/health
# AI API:   http://localhost:8000/internal/v1/health
```

### 4. Run Tests & Builds

```bash
cd ai-service && .venv/Scripts/pytest        # 18 / 18 unit tests passing
cd backend && npm run typecheck && npm run build
cd frontend && npm run typecheck && npm run build
```

---

## Daily Job Logs, Screenshot & Documentation

- **Daily Schedule:** `06:00 UTC` via [daily-sync.yml](.github/workflows/daily-sync.yml) (`daily-sync-log` artifact) and [railway.toml](deployment/railway.toml).
- **Last Run Logs:** `<ADD_PUBLIC_LINK_TO_RAILWAY_OR_GITHUB_ACTIONS_RUN_HERE>`
- **Full Documentation:** [docs/README.md](docs/README.md) · [Architecture](docs/architecture.md) · [Data Flow](docs/data-flow.md) · [Ingestion](docs/ingestion-pipeline.md) · [RAG System](docs/rag-system.md) · [Database](docs/database-design.md) · [API Reference](docs/api-reference.md) · [Delivery Video Script](docs/delivery-video-script.md)

Test query: *"How do I add a YouTube video?"*

![Assistant answering with citations](docs/screenshots/youtube-citation-check.png)

## Security

- Secrets (`.env`, API keys, DB credentials) are never committed or exposed to the browser.
- Service-to-service calls between `backend/` and `ai-service/` require `X-Service-Token` verified via constant-time `hmac.compare_digest`.
