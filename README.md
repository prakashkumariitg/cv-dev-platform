# dev-platform

Shared local setup for my CV projects:

- `1-ai-agent-llm-gateway`: AI support agent with an LLM gateway
- `2-payment-ledger-fraud-detection`: payment ledger with real-time fraud detection

## What's here

| Path | Purpose |
|---|---|
| `docker-compose.yml` | Postgres 16 + pgvector, Redis 7, Redpanda (Kafka API, :19092), Prism mocks of the ledger (:4010) and risk (:4011) APIs, Swagger UI docs (:8081), Jaeger 2.23 for traces (UI :16686, OTLP :4318) |
| `swagger-ui/` | Swagger UI setup: both contracts, with "Try it out" against the mocks |
| `postgres/init/` | Creates the `ledger` and `agent` databases and enables pgvector |
| `contracts/` | API contracts between the projects (OpenAPI, interfaces, event schemas) |
| `data-generator/` | Shared synthetic accounts and transactions with fraud labels |
| `ci-templates/` | GitHub Actions templates copied into the project repos |
| `scripts/smoke.sh` | Checks Postgres, pgvector and Redis |
| `scripts/contract-smoke.sh` | Checks the Prism mocks serve and enforce the contracts |
| `demo/` | The end-to-end demo: builds the ledger, risk service and agent from source and runs the whole story with one command |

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
- Redpanda (Kafka): `localhost:19092`, topic `ledger.transfers` (the ledger's outbox events)
- API docs (Swagger UI): http://localhost:8081. Pick **Prism mock** in the Servers dropdown to use "Try it out".

## End-to-end demo (one command)

From an **empty folder**, with git, Docker (compose v2) and Ollama serving `qwen3:4b` on this machine:

```bash
git clone https://github.com/prakashkumariitg/cv-dev-platform.git 0-dev-platform
sh 0-dev-platform/demo/run.sh        # clones the other two repos beside it, builds, runs, cleans up
```

The three repos sit side by side because the compose file builds each service from its own repo:

- `postgres` and `redis` start first.
- The risk service waits for Redis to be **healthy**, and the ledger waits for Postgres and the risk service.
- The demo container waits for the ledger.

The demo then runs the whole story on the real services:
1. The fraud model holds a ₹40,000 payment.
2. The agent explains it and prepares a dispute.
3. The agent's own token is refused (403).
4. The human confirms with their own token.
5. The demo checks the hold is voided, the money released, the dispute open, and all ledger invariants.


```mermaid
sequenceDiagram
    actor U as User
    participant A as AI agent
    participant L as Ledger
    participant R as Risk service
    actor H as Human (payment app)
    Note over L,R: seed: a new account pays ₹40,000 to a new payee
    L->>R: score the transfer
    R-->>L: hold (0.83: 89x usual payment, new payee, large)
    U->>A: Why is my payment on hold?
    A->>L: list + explain (agent token)
    L-->>A: held, with the model's reasons
    A-->>U: explanation
    U->>A: I didn't make it. Dispute it.
    A->>L: create action intent (agent token)
    L-->>A: awaiting confirmation + summary written by the ledger
    A-xL: confirm (agent token)
    L-->>A: 403 insufficient_scope
    H->>L: read the ledger's summary, confirm (human token)
    Note over L: one transaction: open dispute, void hold, mark executed
    L-->>H: executed: hold voided, ₹40,000 released
```

It exits with the demo's result. First run ~6 min (image downloads and builds); the agent's model calls take most
of the rest. Inside the containers, services reach each other by service name (`http://risk:8090`): `localhost`
would be the container itself. The ledger is on http://localhost:18080 while it runs.

