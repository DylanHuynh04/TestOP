# Beacon RAG Stack — AI-Powered Customer Support Assistant

A Retrieval-Augmented Generation (RAG) customer support assistant and daily knowledge-base synchronization pipeline built with Hexagonal Architecture.

The system automatically collects support articles from a Zendesk Help Center (`ZENDESK_BASE_URL`), detects content changes via SHA-256 hashing, synchronizes Markdown documents into a Vector Store, and generates context-grounded answers with `Article URL:` citations.

## Key Features

- **Automated Knowledge Ingestion:** Scrapes and converts support articles into clean Markdown documents.
- **Change Detection:** Uses SHA-256 hashing to identify `ADDED`, `UPDATED`, `SKIPPED`, and `FAILED` articles.
- **Vector Search:** Programmatically uploads and indexes Markdown files in an OpenAI Vector Store (`static` chunking: `800` max tokens, `200` overlap).
- **Grounded AI Responses:** Uses OpenAI Responses API (`file_search`) with the verbatim support prompt (max 5 bullet points, up to 3 `Article URL:` citations).
- **Scheduled Synchronization:** Supports daily execution via root `Dockerfile` (`exits 0`), Railway Cron, and GitHub Actions.
- **Operations Console:** React + Tailwind dashboard for Chat, Knowledge Base, Ingestion Monitor, and Health diagnostics.

## End-to-End BPMN Process Diagram

Modeled using Mermaid `flowchart LR` with BPMN swimlanes, start/end events, tasks, and gateways:

```mermaid
flowchart LR
    subgraph Lane_Trigger["Scheduler / User"]
        S1(("Start: Daily Cron / Manual"))
        U1(("Start: User Question"))
        U2["View Answer & Article URLs"]
        E2((("End")))
    end

    subgraph Lane_Gateway["Node.js Gateway & React UI"]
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
        A6["Build Verbatim Prompt & Call Responses API"]
        A7["Extract up to 3 Article URLs"]
    end

    subgraph Lane_Data["PostgreSQL & OpenAI"]
        D1[("Upsert PENDING + article_versions")]
        D2["Upload & Poll Vector Store (file_search)"]
        D3[("Mark SYNCED or FAILED")]
        D4[("Retrieve Chunks from Vector Store")]
    end

    %% Ingestion BPMN Flow
    S1 --> A1 --> A2 --> A3 --> G1
    G1 -->|"No (Same SHA-256 & SYNCED)"| A4 --> A5 --> E1
    G1 -->|"Yes (ADDED / UPDATED / FAILED)"| D1 --> D2 --> D3 --> A5

    %% RAG Q&A BPMN Flow
    U1 --> GW1 --> A6 --> D4 --> A6 --> A7 --> GW2 --> U2 --> E2
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, TanStack Query |
| Backend Gateway | Node.js, TypeScript, Express, Zod |
| AI Service | Python 3.11+, FastAPI, BeautifulSoup4, Markdownify |
| Database | PostgreSQL 16, SQLAlchemy, Alembic |
| AI / Retrieval | OpenAI Responses API, Vector Store, `file_search` |
| Infrastructure | Docker, Docker Compose, Railway Cron, GitHub Actions |

## Project Structure

```text
.
├── frontend/              # React + Vite + Tailwind operations console
├── backend/               # Node.js TypeScript API gateway (owns app.* schema)
├── ai-service/            # FastAPI AI & ingestion service (owns ingestion.* schema)
│   ├── data/articles/     # Scraped <slug>.md articles
│   └── main.py            # Standalone daily sync CLI (exits 0)
├── database/              # PostgreSQL init & app.* migrations
├── deployment/            # Railway Cron configuration
├── docs/                  # Architecture, BPMN/data-flow, DB, API, & testing docs
├── Dockerfile             # One-shot daily sync container (exits 0)
├── docker-compose.yml     # Fullstack local stack
├── PRODUCT.md             # Product truth & constraints
└── DESIGN.md              # Design system tokens & rules
```

## Getting Started

### 1. Environment Configuration

```bash
cp .env.sample .env
# Set OPENAI_API_KEY (and OPENAI_VECTOR_STORE_ID after first run)
```

### 2. Run One-Shot Daily Job (Docker — exits `0`)

```bash
docker build -t beacon-daily-sync .
docker run --rm -e API_KEY=sk-your-key-here beacon-daily-sync
```

### 3. Run Fullstack Stack (Docker Compose)

```bash
docker compose up --build
# Frontend: http://localhost:5173
# Backend:  http://localhost:4000/api/v1/health
# AI API:   http://localhost:8000/internal/v1/health
```

### 4. Run Tests

```bash
cd ai-service && .venv/Scripts/pytest        # 14/14 unit tests passing
cd backend && npm run typecheck && npm run build
cd frontend && npm run typecheck && npm run build
```

## Daily Job Logs, Screenshot & Docs

- **Daily Schedule:** `06:00 UTC` via [daily-sync.yml](.github/workflows/daily-sync.yml) (`daily-sync-log` artifact) and [railway.toml](deployment/railway.toml).
- **Last Run Logs:** `<ADD_PUBLIC_LINK_TO_RAILWAY_OR_GITHUB_ACTIONS_RUN_HERE>`
- **Documentation Index:** [docs/README.md](docs/README.md) ([architecture](docs/architecture.md), [data flow](docs/data-flow.md), [ingestion](docs/ingestion-pipeline.md), [RAG](docs/rag-system.md), [database](docs/database-design.md), [API](docs/api-reference.md), [deployment](docs/deployment.md), [config](docs/configuration.md), [testing](docs/testing.md), [troubleshooting](docs/troubleshooting.md)).

Test query: *"How do I add a YouTube video?"*

![Assistant answering with citations](docs/screenshots/youtube-citation-check.png)

## Security

- API keys are loaded from environment variables (`.env` is gitignored).
- React never accesses PostgreSQL, `OPENAI_API_KEY`, or internal service credentials.
- External API errors and ingestion failures are logged without leaking secrets.
