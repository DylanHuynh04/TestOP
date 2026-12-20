# Deployment

## Deployment Topologies

```mermaid
flowchart LR
    subgraph Local["Local Development (docker-compose.yml)"]
        L_FE["frontend (:5173)"] --> L_BE["backend (:4000)"]
        L_BE --> L_AI["ai-service (:8000)"]
        L_BE --> L_PG[("postgres (:5432)")]
        L_AI --> L_PG
    end

    subgraph Cron["Scheduled Daily Sync (06:00 UTC)"]
        GH["GitHub Actions (.github/workflows/daily-sync.yml)"] --> IMG["Root Dockerfile (ai-service/main.py)"]
        RW["Railway Cron (deployment/railway.toml)"] --> IMG
        IMG -->|"Exit 0"| LOGS["daily-sync-log artifact / Railway Logs"]
    end
```

## 1. Standalone One-Shot Daily Job (`Dockerfile`)
Runs `python /app/ai-service/main.py` once, prints structured JSON logs + summary, and exits `0` on `COMPLETED` or `PARTIAL_FAILED`:
```bash
docker build -t beacon-daily-sync .
docker run --rm -e API_KEY=sk-your-key-here beacon-daily-sync
```

## 2. Fullstack Compose (`docker-compose.yml`)
Starts `postgres` (with `database/init.sql` & `001_init_app_schema.sql`), `ai-service` (runs `alembic upgrade head && uvicorn ...`), `backend`, and `frontend`:
```bash
docker compose up --build
```

## 3. Production Scheduling (Not Yet Deployed)
- **Railway Cron:** Configured in `deployment/railway.toml` (`cronSchedule = "0 6 * * *"`).
- **GitHub Actions:** Configured in `.github/workflows/daily-sync.yml` (`cron: "0 6 * * *"`, uploads `daily-sync-log` artifact for 30 days).
- *Status:* Configuration files are committed; live cloud deployment and public log URL require pushing to GitHub/Railway with `OPENAI_API_KEY` set.

