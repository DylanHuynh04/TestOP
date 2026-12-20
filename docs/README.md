# Technical Documentation Index

This directory documents the **Beacon RAG Stack (OptiBot Console)** implementation in `E:\Op`.

| Document | Scope |
| --- | --- |
| [architecture.md](architecture.md) | System architecture, Hexagonal layers, and service boundaries |
| [data-flow.md](data-flow.md) | End-to-end data flow from Zendesk scraping to grounded chat |
| [ingestion-pipeline.md](ingestion-pipeline.md) | Zendesk scraping, Markdown conversion, SHA-256 delta sync, and job lifecycle |
| [rag-system.md](rag-system.md) | OpenAI Responses API (`file_search`), verbatim prompt, and citation extraction |
| [database-design.md](database-design.md) | PostgreSQL `app.*` and `ingestion.*` schemas, ERD, and transaction boundaries |
| [api-reference.md](api-reference.md) | Node.js Gateway (`/api/v1`) and FastAPI (`/internal/v1`) contracts |
| [deployment.md](deployment.md) | Local Docker Compose, standalone root `Dockerfile`, Railway Cron, and GitHub Actions |
| [configuration.md](configuration.md) | Environment variables, `.env.sample`, and security rules |
| [testing.md](testing.md) | Python `pytest`, TypeScript/Vite builds, and live verification status |
| [troubleshooting.md](troubleshooting.md) | Common failure modes and diagnostic steps |
| [delivery-video-script.md](delivery-video-script.md) | Delivery walkthrough script, rubric mapping, and Hexagonal Architecture summary |
| [master-prompts.md](master-prompts.md) | Archive of Master Prompts used to architect and design the system |

