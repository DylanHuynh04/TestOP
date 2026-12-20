# Knowledge Ingestion Pipeline

## 1. Pipeline Overview

The ingestion pipeline (`ai-service/app/application/use_cases/ingest_articles.py`) collects support articles via the Zendesk Help Center API (plus targeted `ZENDESK_EXTRA_QUERIES`), normalizes HTML to clean Markdown, detects changes via SHA-256, and synchronizes changed documents with **Google Gemini `FileSearchStore`** or **OpenAI Vector Store**.

```mermaid
flowchart TD
    START(["Scheduled / Manual / CLI Trigger"]) --> FETCH["Fetch Articles (Zendesk API + extra queries)"]
    FETCH --> SCRAPE["Parse & Clean HTML (BeautifulSoup)"]
    SCRAPE --> VALIDATE{"Non-empty Body?"}

    VALIDATE -->|"No"| SKIP_EMPTY["Log Skipped (EmptyArticleBodyError)"]
    VALIDATE -->|"Yes"| MD["Generate Markdown (+ Article URL header)"]

    MD --> HASH["Calculate SHA-256 (ContentHash)"]
    HASH --> LOOKUP["Load Existing Metadata (Postgres or JSON)"]

    LOOKUP --> COMPARE{"Hash & Status Check"}

    COMPARE -->|"Not Found"| ADD["Classify as ADDED"]
    COMPARE -->|"Hash Changed or FAILED"| UPDATE["Classify as UPDATED"]
    COMPARE -->|"Same Hash & SYNCED"| SKIP["Classify as SKIPPED"]

    ADD --> SYNC["Two-Phase Vector Store Sync"]
    UPDATE --> SYNC
    SKIP --> LOG["Record Result"]
    SKIP_EMPTY --> LOG
    SYNC --> LOG

    LOG --> SUMMARY["Finalize Job Summary"]
    SUMMARY --> END(["Exit 0 / Complete"])
```

## 2. Change Detection Logic

| Condition | Classification | Expected Action |
| --- | --- | --- |
| Article does not exist | `ADDED` | Persist `PENDING`, write `slug.md`, upload & poll Vector Store |
| SHA-256 differs (or prior status was `FAILED`) | `UPDATED` | Increment `article_versions`, upload new doc, delete superseded doc |
| SHA-256 matches and status is `SYNCED` | `SKIPPED` | Skip Vector Store upload |
| Upload or indexing fails | `FAILED` | Mark article `FAILED` and keep prior hash for automatic retry |

## 3. Job Lifecycle

Matches `JobStatus` in `ai-service/app/domain/value_objects.py`:

```mermaid
stateDiagram-v2
    [*] --> RUNNING
    RUNNING --> COMPLETED
    RUNNING --> PARTIAL_FAILED
    RUNNING --> FAILED
    COMPLETED --> [*]
    PARTIAL_FAILED --> [*]
    FAILED --> [*]
```

## 4. Replacement, MIME & Retry Semantics

- **Two-phase safety:** Articles are persisted as `PENDING` before calling Gemini/OpenAI; indexing runs **outside** the database transaction.
- **No false `SYNCED` state:** `mark_synced` is called **only** after indexing returns `completed`.
- **Gemini Markdown upload:** `GeminiFileSearchStoreAdapter` explicitly sets `mime_type="text/markdown"` so temporary files index reliably across Windows and Linux.
- **Safe replacement:** After a replacement document finishes indexing, the previous document/file ID is deleted.
- **Standalone mode:** Without `DATABASE_URL`, `main.py` stores state in `.sync_state.json` and `.sync_jobs.json` inside `ARTICLES_OUTPUT_DIR`.
