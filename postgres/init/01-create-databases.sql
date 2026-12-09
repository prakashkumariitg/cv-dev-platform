-- Runs automatically the first time the Postgres volume is created.
-- To re-run: docker compose down -v && docker compose up -d --wait

-- Project A: the payment ledger
CREATE DATABASE ledger;

-- Project C: agent evals, conversation state and the pgvector semantic cache
CREATE DATABASE agent;
\connect agent
CREATE EXTENSION IF NOT EXISTS vector;
