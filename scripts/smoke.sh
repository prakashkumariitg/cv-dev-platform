#!/usr/bin/env bash
# Checks that the shared stack is up and correct. Run from the 0-dev-platform folder.
set -euo pipefail
USER_NAME="${POSTGRES_USER:-dev}"

echo "Postgres databases:"
docker compose exec -T postgres psql -U "$USER_NAME" -d postgres -tAc \
  "select datname from pg_database where datname in ('ledger','agent') order by 1" | tee /tmp/dbs.txt
grep -qx agent /tmp/dbs.txt && grep -qx ledger /tmp/dbs.txt

echo "pgvector extension in 'agent':"
docker compose exec -T postgres psql -U "$USER_NAME" -d agent -tAc \
  "select extname from pg_extension where extname='vector'" | grep -qx vector && echo "vector"

echo "Redis:"
docker compose exec -T redis redis-cli ping | grep -q PONG && echo "PONG"

echo "OK: shared stack is healthy"
