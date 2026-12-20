# Database Design

The system uses a single PostgreSQL 16 instance with **two strictly isolated schemas** (`database/init.sql`):
- **`ingestion.*`** — Owned by `ai-service/` and migrated via **Alembic** (`ai-service/alembic/versions/001_init_ingestion_schema.py`).
- **`app.*`** — Owned by `backend/` and migrated via **versioned SQL** (`database/migrations/001_init_app_schema.sql`).

## Entity-Relationship Diagram

Derived directly from `ai-service/app/infrastructure/db/models.py` and `database/migrations/001_init_app_schema.sql`:

```mermaid
erDiagram
    INGESTION_ARTICLES ||--o{ INGESTION_ARTICLE_VERSIONS : "has versions"
    INGESTION_ARTICLES ||--o| INGESTION_VECTOR_STORE_FILES : "synced as"
    INGESTION_JOBS ||--o{ INGESTION_LOGS : "records"
    INGESTION_ARTICLES ||--o{ INGESTION_LOGS : "referenced by"
    APP_CONVERSATIONS ||--o{ APP_MESSAGES : "contains"

    INGESTION_ARTICLES {
        uuid id PK
        bigint external_id UK
        text slug UK
        text title
        text source_url
        varchar locale
        varchar current_sha256
        text markdown_path
        timestamptz source_updated_at
        varchar sync_status
        timestamptz created_at
        timestamptz updated_at
    }

    INGESTION_ARTICLE_VERSIONS {
        uuid id PK
        uuid article_id FK
        int version_number
        varchar sha256
        text markdown_content
        timestamptz created_at
    }

    INGESTION_VECTOR_STORE_FILES {
        uuid id PK
        uuid article_id FK,UK
        text vector_store_id
        text openai_file_id UK
        varchar uploaded_sha256
        int chunk_count
        varchar status
        text last_error
        timestamptz synced_at
    }

    INGESTION_JOBS {
        uuid id PK
        varchar trigger_type
        varchar status
        int added_count
        int updated_count
        int skipped_count
        int failed_count
        int total_chunks_embedded
        text error_summary
        timestamptz started_at
        timestamptz finished_at
    }

    INGESTION_LOGS {
        uuid id PK
        uuid job_id FK
        uuid article_id FK
        varchar action
        text message
        jsonb metadata
        timestamptz created_at
    }

    APP_CONVERSATIONS {
        uuid id PK
        text title
        timestamptz created_at
        timestamptz updated_at
    }

    APP_MESSAGES {
        uuid id PK
        uuid conversation_id FK
        text role
        text content
        jsonb citations
        jsonb metadata
        timestamptz created_at
    }
```

## Indexes, Standalone Fallback & Transaction Safety

- **Indexes:** `idx_articles_sync_status`, `idx_articles_title`, `idx_ingestion_jobs_started_at`, `idx_ingestion_logs_job_action`, `idx_messages_conversation_created_at`, `idx_conversations_updated_at`.
- **Two-phase Vector Store sync:** `SqlAlchemyArticleRepository.upsert_pending` commits `PENDING` + a new `ArticleVersionModel` before calling Gemini/OpenAI. Only after indexing completes does `mark_synced` update `sync_status = 'SYNCED'` and `vector_store_files`.
- **Standalone CLI fallback:** When `DATABASE_URL` is unset in `main.py`, state persists to `ai-service/data/articles/.sync_state.json` and `.sync_jobs.json` (both gitignored) so `docker run -e API_KEY=...` works without PostgreSQL.
