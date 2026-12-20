# Data Flow

This document traces how support documentation moves from the configured Zendesk Help Center (`ZENDESK_BASE_URL`) into PostgreSQL and the Vector Store, and how user questions are answered through the Node.js gateway and FastAPI AI service.

```mermaid
flowchart TD
    ZD["Zendesk Help Center API (ZENDESK_BASE_URL)"] --> SCR["ZendeskScraperAdapter (httpx)"]
    SCR --> CONV["BeautifulSoupMarkdownConverter"]
    CONV --> MD["Normalized Markdown + Article URL Header"]
    MD --> HASH["ContentHash.from_text (SHA-256)"]

    HASH --> FS["ai-service/data/articles/<slug>.md"]
    HASH --> PG_ING[("PostgreSQL ingestion.* (articles, article_versions, vector_store_files)")]
    HASH --> VS["OpenAI Vector Store (static 800 / 200 overlap)"]

    USER["User Browser (React + TanStack Query)"] -->|"REST JSON (/api/v1)"| GW["Node.js Express Gateway (backend/)"]
    GW -->|"Persist USER & ASSISTANT messages"| PG_APP[("PostgreSQL app.* (conversations, messages)")]
    GW -->|"POST /internal/v1/chat/ask (X-Service-Token)"| AI["FastAPI AI Service (ai-service/)"]
    AI -->|"client.responses.create (file_search)"| OAI["OpenAI Responses API"]
    OAI <-->|"Retrieve top chunks"| VS
    OAI -->|"Answer + file_search_call.results"| AI
    AI -->|"extract_citations (max 3 Article URLs)"| GW
    GW -->|"JSON response + citations"| USER
```

## Key Data Boundaries

1. **Ingestion ownership (`ai-service/`):** Only FastAPI (and the `ai-service/main.py` CLI) writes to `ingestion.*`, writes `.md` files to `ai-service/data/articles/`, and mutates the OpenAI Vector Store.
2. **Conversation ownership (`backend/`):** Only the Node.js gateway writes to `app.conversations` and `app.messages`.
3. **Browser isolation (`frontend/`):** React communicates exclusively with `/api/v1` on the Node.js gateway and never accesses PostgreSQL, `OPENAI_API_KEY`, or `INTERNAL_SERVICE_TOKEN`.

