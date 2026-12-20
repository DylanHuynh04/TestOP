-- Database initialization script
-- Creates isolated schemas to enforce strict service ownership:
--   app       -> owned by Node.js Gateway (conversations, messages)
--   ingestion -> owned by Python FastAPI Service (articles, versions, jobs, logs, vector_store_files)

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS app;
CREATE SCHEMA IF NOT EXISTS ingestion;

