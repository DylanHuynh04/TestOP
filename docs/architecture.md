# System Architecture

## 1. Architectural Overview

Beacon RAG Stack separates the user interface, application gateway, and AI knowledge-processing service using **Hexagonal Architecture (Ports & Adapters)** with a fault-tolerant multi-provider AI chain.

```mermaid
flowchart TB
    subgraph Presentation["Presentation Layer (frontend/)"]
        FE["React + TypeScript + Vite"]
        PAGES["Dashboard | AI Chat | Knowledge Base | Monitor | Settings"]
        FE --> PAGES
    end

    subgraph Application["Gateway Layer (backend/)"]
        GW["Node.js Gateway (Express + Zod)"]
        API["REST API (/api/v1)"]
        GW --> API
    end

    subgraph AI["AI & Ingestion Layer (ai-service/)"]
        FAST["FastAPI (/internal/v1)"]
        CLI["main.py Daily Sync CLI"]
        INGEST["IngestArticlesUseCase<br/>Zendesk + BS4 + SHA-256"]
        RAG["AnswerQuestionUseCase<br/>FaultTolerantLLMAdapter"]

        FAST --> INGEST
        CLI --> INGEST
        FAST --> RAG
    end

    subgraph Persistence["Persistence & AI Providers"]
        DB_APP[("PostgreSQL (app schema)")]
        DB_ING[("PostgreSQL (ingestion schema)")]
        FS["Markdown Files (data/articles/)"]
        GEM["Gemini 2.0 / 2.5 Flash + FileSearchStore"]
        POL["Pollinations.ai Text API"]
        OAI["OpenAI Responses API + Vector Store"]
    end

    PAGES --> GW
    GW -->|"X-Service-Token"| FAST
    API --> DB_APP
    INGEST --> DB_ING
    INGEST --> FS
    INGEST --> GEM
    INGEST --> OAI
    RAG --> GEM
    RAG --> POL
    RAG --> OAI
    POL -.->|"local_retriever.py"| FS
```

## 2. Service Responsibilities

| Component | Responsibility |
| --- | --- |
| **React Frontend (`frontend/`)** | 5-page operations console, TanStack Query state, Markdown & citation rendering |
| **Node.js Gateway (`backend/`)** | Public REST API (`/api/v1`), Zod validation, `app.*` schema (`conversations`, `messages`), in-memory fallback when PG is offline |
| **FastAPI (`ai-service/`)** | Scraping, Markdown normalization, SHA-256 delta sync, `ingestion.*` schema, fault-tolerant RAG |
| **CLI (`ai-service/main.py`)** | Standalone daily cron job; supports PostgreSQL or `local-json` state and exits `0` |
| **PostgreSQL** | Persistent `app.*` and `ingestion.*` schemas (strictly isolated, zero shared mutable tables) |
| **Vector Stores** | Primary **Google Gemini `FileSearchStore`** or optional **OpenAI Vector Store** (`800` / `200` overlap) |
| **Fallback LLM** | **Pollinations.ai Text API** grounded with local Markdown retrieval (`local_retriever.py`) |

## 3. Design Principles

- Strict Hexagonal Architecture (`Domain` → `Ports` → `Application` → `Infrastructure` → `Presentation`).
- Explicit service boundaries (`backend/` owns `app.*`, `ai-service/` owns `ingestion.*`).
- Two-phase Vector Store sync safety (`PENDING` → `SYNCED` / `FAILED`).
- Fault-tolerant provider failover so quota exhaustion (`429`) never breaks support Q&A.
- Source-grounded AI responses with canonical `Article URL:` citations.

## 4. Request Boundaries

The Node.js gateway (`backend/`) is the sole frontend-facing entry point. The Python AI service (`ai-service/`) owns AI and ingestion workflows and protects internal routes with `X-Service-Token`. React never accesses PostgreSQL, AI API keys, or internal service tokens directly.
