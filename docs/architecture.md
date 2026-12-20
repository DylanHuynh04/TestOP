# System Architecture

## 1. Architectural Overview

Beacon RAG Stack (OptiBot Console) separates the user interface, application gateway, and AI knowledge-processing service using Hexagonal Architecture (Ports & Adapters).

```mermaid
flowchart TB
    subgraph Presentation["Presentation Layer"]
        FE["React Frontend"]
        PAGES["Dashboard | Chat | Knowledge Base | Monitor | Settings"]
        FE --> PAGES
    end

    subgraph Application["Application Layer (backend/)"]
        GW["Node.js Gateway (Express + Zod)"]
        API["REST API (/api/v1)"]
        GW --> API
    end

    subgraph AI["AI and Ingestion Layer (ai-service/)"]
        FAST["FastAPI (/internal/v1)"]
        SCRAPER["Zendesk Scraper"]
        NORMALIZER["Markdown Normalizer"]
        DETECTOR["SHA-256 Change Detector"]
        RAG["RAG Orchestrator"]

        FAST --> SCRAPER
        SCRAPER --> NORMALIZER
        NORMALIZER --> DETECTOR
        FAST --> RAG
    end

    subgraph Persistence["Persistence Layer"]
        DB[("PostgreSQL (app.* & ingestion.*)")]
        VS["OpenAI Vector Store"]
        FS["Article Markdown Files (data/articles/)"]
    end

    PAGES --> GW
    GW --> FAST
    API --> DB
    DETECTOR --> DB
    DETECTOR --> FS
    DETECTOR --> VS
    RAG --> VS
```

## 2. Service Responsibilities

| Component | Responsibility |
| --- | --- |
| **React Frontend (`frontend/`)** | User interface, TanStack Query state, and interaction |
| **Node.js Gateway (`backend/`)** | Public REST API, Zod validation, `app.*` schema (`conversations`, `messages`), and proxy |
| **FastAPI (`ai-service/`)** | Scraping, Markdown normalization, SHA-256 delta sync, `ingestion.*` schema, and RAG |
| **PostgreSQL** | Persistent application (`app.*`) and ingestion (`ingestion.*`) metadata |
| **Article Storage** | Normalized `<slug>.md` knowledge documents |
| **OpenAI Vector Store** | Managed chunking (`800` / `200` overlap) and semantic retrieval |
| **Responses API** | Context-grounded answer generation via `file_search` |

## 3. Design Principles

- Separation of concerns (Hexagonal Architecture: Domain → Ports → Application → Infrastructure → Presentation).
- Explicit service boundaries (`backend/` owns `app.*`, `ai-service/` owns `ingestion.*`; no shared mutable tables).
- Reusable application components.
- Persistent ingestion metadata and two-phase Vector Store sync safety.
- Traceable synchronization operations.
- Source-grounded AI responses with canonical `Article URL:` citations.

## 4. Request Boundaries

The Node.js gateway (`backend/`) is the frontend-facing application entry point. The Python AI service (`ai-service/`) owns AI and ingestion workflows and is protected by `X-Service-Token`. React never accesses PostgreSQL, `OPENAI_API_KEY`, or internal service credentials directly.

