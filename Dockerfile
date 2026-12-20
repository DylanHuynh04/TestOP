# Root Dockerfile — Daily Scraper & Delta Vector Store Uploader
# Usage (per take-home rubric):
#   docker build -t beacon-daily-sync .
#   docker run --rm -e API_KEY=sk-... beacon-daily-sync
# Runs once and exits 0.

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/ai-service

WORKDIR /app

COPY ai-service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY ai-service ./ai-service

RUN mkdir -p /app/ai-service/data/articles

CMD ["python", "/app/ai-service/main.py"]

