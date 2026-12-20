<div align="center">

# Beacon RAG Stack — Grounded AI Support & Delta-Sync Engine

<p>
  <img src="https://img.shields.io/badge/ARCHITECTURE-HEXAGONAL-0F766E?style=for-the-badge" alt="Hexagonal Architecture" />
  <img src="https://img.shields.io/badge/PYTHON-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/FASTAPI-AI_SERVICE-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/NODE.JS-22+-339933?style=for-the-badge&logo=nodedotjs&logoColor=white" alt="Node.js 22+" />
  <img src="https://img.shields.io/badge/TYPESCRIPT-STRICT-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
</p>
<p>
  <img src="https://img.shields.io/badge/REACT-18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React 18" />
  <img src="https://img.shields.io/badge/POSTGRESQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL 16" />
  <img src="https://img.shields.io/badge/GEMINI-2.0_FLASH-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini 2.0 Flash" />
  <img src="https://img.shields.io/badge/OPENAI-FILE_SEARCH-11181C?style=for-the-badge&logo=openai&logoColor=white" alt="OpenAI File Search" />
  <img src="https://img.shields.io/badge/DOCKER-EXIT_0_JOB-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/PYTEST-18%2F18_PASS-15803D?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest 18/18 Pass" />
</p>

<p>
  <a href="docs/README.md">Docs Index</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/data-flow.md">Data Flow</a> ·
  <a href="docs/ingestion-pipeline.md">Ingestion Pipeline</a> ·
  <a href="docs/rag-system.md">RAG System</a> ·
  <a href="docs/database-design.md">Database ERD</a> ·
  <a href="docs/api-reference.md">API Reference</a> ·
  <a href="docs/delivery-video-script.md">10-Min Video Script (EN/VI)</a> ·
  <a href="docs/master-prompts.md">Master Prompts</a>
</p>

</div>

A production-minded **Retrieval-Augmented Generation (RAG)** customer support platform and automated daily knowledge-base synchronization pipeline built with **Hexagonal Architecture (Ports & Adapters)**.

The system scrapes Zendesk Help Center articles (`ZENDESK_BASE_URL`), normalizes HTML into clean Markdown, detects content changes via **SHA-256**, synchronizes deltas into a managed Vector Store (**Google Gemini `FileSearchStore`** or **OpenAI Vector Store**), and serves grounded answers with `Article URL:` citations through a **Fault-Tolerant AI Chain**.

---

## Key Capabilities

- **Idempotent Scraping & Normalization:** Paginated Zendesk Help Center ingestion (`ZendeskScraperAdapter`), HTML noise removal (`BeautifulSoupMarkdownConverter`), preserving ATX headings, relative links, code blocks, and canonical `Article URL:` headers.
- **SHA-256 Delta Synchronization:** Two-phase sync (`PENDING` → `SYNCED` / `FAILED`) ensures failed uploads are never falsely marked synced and are automatically retried on the next run.
- **Fault-Tolerant AI Chain:** `Gemini 2.0 Flash` (`FileSearchStore`) → `Gemini 2.5 Flash` → `Pollinations.ai Text API` (with local Markdown retrieval) → `OpenAI Responses API` (`file_search`).
- **Strict Grounding & Citations:** Enforces verbatim support instructions (concise, max 5 bullet points, up to 3 clickable `Article URL:` citations).
- **Operations Console:** 5-page React + TypeScript + Tailwind dashboard (`Dashboard`, `AI Chat`, `Knowledge Base`, `Ingestion Monitor`, `Settings`).
- **Daily Automation:** Root `Dockerfile` (`main.py` runs once and exits `0`), Docker Compose, Railway Cron, and GitHub Actions (`06:00 UTC`).

---

## 1. BPMN Process Diagrams

### 1a. Daily Delta-Sync Ingestion Flow

```mermaid
flowchart LR
    subgraph L_Trig["Scheduler / CLI"]
        S1(["Start: Cron / CLI"])
        E1(["End: Exit 0"])
    end

    subgraph L_AI["FastAPI AI Service / main.py"]
        A1["Fetch Zendesk Articles"]
        A2["Clean HTML to Markdown"]
        A3["Compute SHA-256 Hash"]
        G1{"New or Changed?"}
        A4["Skip Unchanged"]
        A5["Log Counts & Summary"]
    end

    subgraph L_Store["PostgreSQL / Vector Store"]
        D1[("Save PENDING + Version")]
        D2["Upload & Poll Index"]
        D3[("Mark SYNCED or FAILED")]
    end

    S1 --> A1 --> A2 --> A3 --> G1
    G1 -->|"No (Same SHA-256)"| A4 --> A5
    G1 -->|"Yes (ADD / UPD / FAIL)"| D1 --> D2 --> D3 --> A5
    A5 --> E1
```

### 1b. Grounded RAG Q&A Flow

```mermaid
flowchart LR
    subgraph L_User["User / React UI"]
        U1(["Start: Ask Question"])
        U2["Render Markdown & Citations"]
        E2(["End"])
    end

    subgraph L_GW["Node.js Gateway"]
        GW1["Validate & Save User Msg"]
        GW2["Save Assistant Reply"]
    end

    subgraph L_RAG["FastAPI AI Service"]
        R1["Build Verbatim Prompt"]
        R2["Extract up to 3 URLs"]
    end

    subgraph L_LLM["AI Chain & Vector Store"]
        M1["Gemini / Pollinations / OpenAI"]
        V1[("Retrieve Top Chunks")]
    end

    U1 --> GW1 --> R1 --> M1 --> V1 --> R2 --> GW2 --> U2 --> E2
```

---

## 2. Hexagonal Architecture (Ports & Adapters)

Dependencies point **inward only**. Domain entities and business rules have zero dependencies on FastAPI, SQLAlchemy, Express, or AI SDKs.

```mermaid
flowchart TB
    subgraph Driving["Driving Adapters (Inbound)"]
        FE["React UI"]
        GW["Express Routes + Zod"]
        API["FastAPI Routers"]
        CLI["main.py CLI / Cron"]
    end

    subgraph Core["Application Core"]
        UC["Use Cases<br/>IngestArticlesUseCase<br/>AnswerQuestionUseCase<br/>CheckHealthUseCase"]
        PORTS["Ports (Interfaces)<br/>ArticleRepository · ScraperPort<br/>VectorStorePort · LLMPort"]
        DOM["Domain Layer<br/>Article · IngestionJob · ContentHash<br/>Citation · DomainException"]
    end

    subgraph Driven["Driven Adapters (Outbound)"]
        DB["SQLAlchemy / pg Pool / local-json"]
        SCR["ZendeskScraper + BS4 Markdown"]
        AI["Gemini · Pollinations · OpenAI"]
    end

    FE --> GW --> API
    API --> UC
    CLI --> UC
    UC --> DOM
    UC --> PORTS
    DB -.->|"implements"| PORTS
    SCR -.->|"implements"| PORTS
    AI -.->|"implements"| PORTS
```

---

## 3. System Architecture & Service Boundaries

```mermaid
flowchart TB
    U["User Browser"] --> FE["React + TypeScript + Vite (frontend/)"]
    FE -->|"REST JSON /api/v1"| GW["Node.js + Express + Zod (backend/)"]
    GW -->|"Owns app schema"| DB_APP[("PostgreSQL: app.conversations, app.messages")]
    GW -->|"Internal HTTP + X-Service-Token"| AI["FastAPI AI Service (ai-service/)"]

    AI -->|"Owns ingestion schema"| DB_ING[("PostgreSQL: ingestion.articles, jobs, logs")]
    AI -->|"Writes slug.md"| FS["Markdown Store (ai-service/data/articles/)"]
    AI -->|"Primary & Fallback 1"| GEM["Gemini 2.0 / 2.5 Flash + FileSearchStore"]
    AI -->|"Fallback 2"| POL["Pollinations.ai Text API + Local Retriever"]
    AI -->|"Optional Fallback 3"| OAI["OpenAI Responses API + Vector Store"]
```

---

## 4. RAG Question-Answering Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant GW as Node.js Gateway
    participant AI as FastAPI AI Service
    participant LLM as Fault-Tolerant AI Chain
    participant VS as Vector Store / Local MD

    User->>UI: Ask "How do I add a YouTube video?"
    UI->>GW: POST /api/v1/chat/conversations/:id/messages
    GW->>AI: POST /internal/v1/chat/ask (X-Service-Token)
    AI->>LLM: Verbatim prompt + file_search tool
    LLM->>VS: Retrieve top matching chunks
    VS-->>LLM: Relevant Markdown excerpts + Article URLs
    LLM-->>AI: Grounded answer (max 5 bullets)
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
    RUNNING --> COMPLETED: All articles processed with 0 failures
    RUNNING --> PARTIAL_FAILED: 1 or more articles failed (auto-retried next run)
    RUNNING --> FAILED: Fatal scraper or store initialization error
    COMPLETED --> [*]
    PARTIAL_FAILED --> [*]
    FAILED --> [*]
```

---

## Technical Stack & Architecture

| Layer | Technologies & Patterns |
| --- | --- |
| **Architecture** | **Hexagonal Architecture (Ports & Adapters)**, Modular BFF, Dependency Inversion (`Domain` → `Ports` → `Application` → `Infrastructure` → `Presentation`), Two-Phase Sync Safety |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS, TanStack Query, React Router, Lucide Icons (`IBM Plex Sans` / `IBM Plex Mono` design system) |
| **API Gateway (`backend/`)** | Node.js 22+, TypeScript, Express 4, Zod validation, Axios, `pg` connection pool (owns `app.*` schema) |
| **AI & Ingestion (`ai-service/`)** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, `httpx`, BeautifulSoup4, Markdownify (owns `ingestion.*` schema) |
| **Data Processing & Sync** | Zendesk Help Center API (paginated + `ZENDESK_EXTRA_QUERIES`), HTML-to-Markdown normalization, SHA-256 delta detection (`ContentHash`) |
| **AI & Fault-Tolerant RAG** | Google GenAI (`gemini-2.0-flash` + `FileSearchStore`) → `gemini-2.5-flash` → Pollinations.ai Text API (`local_retriever.py`) → OpenAI Responses API (`file_search`, static `800`/`200` overlap) |
| **Database & Fallback** | PostgreSQL 16 (isolated `app` and `ingestion` schemas) + standalone `local-json` (`.sync_state.json` / `.sync_jobs.json`) and in-memory chat fallback |
| **Security & Reliability** | Environment-only secrets (`.env.sample`), constant-time `X-Service-Token` (`hmac.compare_digest`), CORS whitelist, placeholder-key filtering, exponential retry backoff |
| **Testing & Quality** | `pytest` (18/18 unit tests passing), TypeScript strict checks (`tsc --noEmit`), Vite production build |
| **Infrastructure & CI/CD** | Docker (root one-shot `Dockerfile` exiting `0`), Docker Compose, Railway Cron (`06:00 UTC`), GitHub Actions (`daily-sync.yml` + artifact logs) |

---

## Project Structure

```text
.
├── frontend/                  # React + Vite + Tailwind operations console
├── backend/                   # Node.js TypeScript API Gateway (owns app.* schema)
├── ai-service/                # FastAPI Hexagonal AI & ingestion service (owns ingestion.* schema)
│   ├── app/                   # domain/, application/, infrastructure/, presentation/
│   ├── alembic/               # Database migrations for ingestion.*
│   ├── data/articles/         # Normalized <slug>.md artifacts (gitignored)
│   ├── tests/                 # Pytest unit test suite (18 tests)
│   └── main.py                # Standalone daily sync CLI (exits 0)
├── database/                  # PostgreSQL schema initialization & app.* migrations
├── deployment/                # Railway Cron configuration (railway.toml)
├── docs/                      # Architecture, API, DB, deployment, testing & 10-min video script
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
# Set ZENDESK_BASE_URL, plus GEMINI_API_KEY (free tier) or OPENAI_API_KEY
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

## Chunking, Citation & Daily Job

- **Chunking:** OpenAI static chunking (`max_chunk_size_tokens=800`, `chunk_overlap_tokens=200`); Gemini `FileSearchStore` managed chunking with deterministic local chunk-count estimation logged per file (`59` articles, `259` estimated chunks in the latest verified run).
- **Daily Schedule:** `06:00 UTC` via [daily-sync.yml](.github/workflows/daily-sync.yml) (`daily-sync-log` artifact) and [railway.toml](deployment/railway.toml).
- **Last Run Logs:** `<ADD_PUBLIC_LINK_TO_RAILWAY_OR_GITHUB_ACTIONS_RUN_HERE>`
- **Documentation Index:** [docs/README.md](docs/README.md) · [Architecture](docs/architecture.md) · [Data Flow](docs/data-flow.md) · [Ingestion](docs/ingestion-pipeline.md) · [RAG System](docs/rag-system.md) · [Database](docs/database-design.md) · [API Reference](docs/api-reference.md) · [10-Min Video Script](docs/delivery-video-script.md)

Test query: *"How do I add a YouTube video?"*

*(Add live screenshot at `docs/screenshots/youtube-citation-check.png` after final run.)*

## Security

- Secrets (`.env`, API keys, DB credentials) are gitignored and never exposed to the browser.
- Service-to-service calls between `backend/` and `ai-service/` verify `X-Service-Token` using constant-time `hmac.compare_digest`.
