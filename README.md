# dev-platform

Shared local setup for my CV projects:

- `1-ai-agent-llm-gateway`: AI support agent with an LLM gateway
- `2-payment-ledger-fraud-detection`: payment ledger with real-time fraud detection

## What's here

| Path | Purpose |
|---|---|
| `docker-compose.yml` | Postgres 16 + pgvector, Redis 7, Prism mocks of the ledger (:4010) and risk (:4011) APIs, Swagger UI docs (:8081), Jaeger 2.23 for traces (UI :16686, OTLP :4318) |
| `swagger-ui/` | Swagger UI setup: both contracts, with "Try it out" against the mocks |
| `postgres/init/` | Creates the `ledger` and `agent` databases and enables pgvector |
| `contracts/` | API contracts between the projects (OpenAPI, interfaces, event schemas) |
| `data-generator/` | Shared synthetic accounts and transactions with fraud labels |
| `ci-templates/` | GitHub Actions templates copied into the project repos |
| `scripts/smoke.sh` | Checks Postgres, pgvector and Redis |
| `scripts/contract-smoke.sh` | Checks the Prism mocks serve and enforce the contracts |

## Quick start

```bash
cp .env.example .env          # optional: override ports or passwords
docker compose up -d --wait   # start Postgres and Redis
bash scripts/smoke.sh         # verify databases
bash scripts/contract-smoke.sh  # verify API mocks
docker compose down           # stop (add -v to wipe data)
```

Connection strings (defaults):

- Ledger DB: `postgresql://dev:devpass@localhost:5432/ledger`
- Agent DB: `postgresql://dev:devpass@localhost:5432/agent`
- Redis: `redis://localhost:6379`
- API docs (Swagger UI): http://localhost:8081. Pick **Prism mock** in the Servers dropdown to use "Try it out".
