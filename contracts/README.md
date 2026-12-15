# API contracts

The single source of truth for how the projects talk to each other. Change a contract here first, bump its version, then update the projects.

| File | Owner | Used by | Planned |
|---|---|---|---|
| `ledger-openapi.yaml` | 2-payment-ledger-fraud-detection | 1-ai-agent-llm-gateway (tools), Prism mock on :4010 | **v0.2** (15 Dec): `owner_id` on account creation; intents and disputes now real in the ledger |
| `risk-openapi.yaml` | risk service (inside project A) | ledger service, Prism mock on :4011 | **v0.1 done** (11 Dec) |
| `vector_index.py` (`VectorIndex` protocol) | 1-ai-agent-llm-gateway | pgvector adapter now, C++ engine later (optional) | January |
| `events/*.json` (Kafka event schemas) | project A | outbox consumers | January |

## Rules for changing a contract

1. Edit the YAML here first and bump `info.version` (0.1.0 → 0.2.0 for additions; breaking changes need a note in the PR).
2. Lint: `docker run --rm -v "$PWD/contracts:/work" -w /work stoplight/spectral:6 lint --ruleset .spectral.yaml ledger-openapi.yaml risk-openapi.yaml`
3. Restart the mocks: `docker compose restart prism-ledger prism-risk`, then `bash scripts/contract-smoke.sh`.
4. Update the projects that use it.

## Key design choices (v0.1)

- Money is integer minor units (paise). `12550` = ₹125.50.
- Every `POST` to the ledger needs an `Idempotency-Key`; replays return the stored response with `Idempotent-Replayed: true`.
- A transfer always returns `201` with `status` = `posted`, `held` or `blocked`, plus a `risk` object with reasons.
- The agent can only *request* money-moving actions (action intents). Only a human token with `intents:confirm` can confirm them.
- Errors use RFC 9457 problem details with a stable `code`.
