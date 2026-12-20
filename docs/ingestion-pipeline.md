# Knowledge Ingestion Pipeline

## 1. Pipeline Overview

The ingestion pipeline (`ai-service/app/application/use_cases/ingest_articles.py`) collects support articles via the Zendesk Help Center API, normalizes their HTML to Markdown, detects changes via SHA-256, and synchronizes changed documents with the OpenAI Vector Store.

```mermaid
flowchart TD
    START(["Scheduled / Manual Trigger"]) --> FETCH["Fetch Articles (Zendesk API)"]
    FETCH --> SCRAPE["Parse & Clean HTML"]
    SCRAPE --> VALIDATE{"Non-empty Body?"}

    VALIDATE -->|"No"| SKIP_EMPTY["Log Skipped (EmptyArticleBodyError)"]
    VALIDATE -->|"Yes"| MD["Generate Markdown (+ Article URL)"]

    MD --> HASH["Calculate SHA-256"]
    HASH --> LOOKUP["Load Existing Article Metadata"]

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
    SUMMARY --> END(["Complete"])
```

## 2. Change Detection Logic

| Condition | Classification | Expected Action |
| --- | --- | --- |
| Article does not exist | `ADDED` | Upsert `PENDING`, write `<slug>.md`, upload & index |
| SHA-256 differs (or prior status was `FAILED`) | `UPDATED` | Increment `article_versions`, upload new file, delete old file |
| SHA-256 matches and status is `SYNCED` | `SKIPPED` | Skip Vector Store upload |
| Upload or indexing fails | `FAILED` | Mark article `FAILED` and keep prior `uploaded_sha256` for automatic retry |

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

## 4. Replacement & Retry Semantics

- **Two-phase safety:** Articles are first persisted as `PENDING` in PostgreSQL (`ingestion.articles` + `ingestion.article_versions`), and the OpenAI upload + `create_and_poll` runs **outside** the database transaction.
- **No false `SYNCED` state:** `mark_synced` is called **only** when OpenAI returns `status == "completed"`.
- **Safe replacement:** When an updated article finishes indexing, the previous `openai_file_id` is detached from the Vector Store and deleted from OpenAI Files.
- **Automatic retry:** Any article marked `FAILED` is automatically retried on the next scheduled or manual run.

