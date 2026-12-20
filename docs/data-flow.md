# Data Flow

This document traces how support documentation moves from the configured Zendesk Help Center (`ZENDESK_BASE_URL`) into storage and Vector Stores, and how user questions are answered through the Node.js gateway and FastAPI AI service.

```mermaid
flowchart TD
    ZD["Zendesk Help Center API (ZENDESK_BASE_URL)"] --> SCR["ZendeskScraperAdapter (httpx + extra queries)"]
    SCR --> CONV["BeautifulSoupMarkdownConverter"]
    CONV --> MD["Normalized Markdown + Article URL Header"]
    MD --> HASH["ContentHash.from_text (SHA-256)"]

    HASH --> FS["Markdown Files (ai-service/data/articles/)"]
    HASH --> PG_ING[("PostgreSQL ingestion schema or local-json")]
    HASH --> VS["Gemini FileSearchStore or OpenAI Vector Store"]

    USER["User Browser (React + TanStack Query)"] -->|"REST JSON /api/v1"| GW["Node.js Express Gateway (backend/)"]
    GW -->|"Persist messages"| PG_APP[("PostgreSQL app schema or memory")]
    GW -->|"POST /internal/v1/chat/ask"| AI["FastAPI AI Service (ai-service/)"]
    AI -->|"FaultTolerantLLMAdapter"| LLM["Gemini 2.0/2.5 Flash / Pollinations / OpenAI"]
    LLM -->|"Retrieve chunks"| VS
    VS -->|"Relevant excerpts + URLs"| LLM
    LLM -->|"Answer"| AI
    AI -->|"extract_citations (max 3 URLs)"| GW
    GW -->|"JSON response + citations"| USER
```

## Key Data Boundaries

1. **Ingestion ownership (`ai-service/`):** Only FastAPI (and the `ai-service/main.py` CLI) writes to `ingestion.*`, writes Markdown files to `ai-service/data/articles/`, and mutates the Vector Store.
2. **Conversation ownership (`backend/`):** Only the Node.js gateway writes to `app.conversations` and `app.messages` (with an in-memory fallback when PostgreSQL is offline during local demos).
3. **Browser isolation (`frontend/`):** React communicates exclusively with `/api/v1` via Vite proxy / Gateway and never accesses PostgreSQL, AI API keys, or `INTERNAL_SERVICE_TOKEN`.
