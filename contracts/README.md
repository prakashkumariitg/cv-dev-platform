# API contracts

The single source of truth for how the projects talk to each other. Change a contract here first, bump its version, then update the projects.

| File | Owner | Used by | Planned |
|---|---|---|---|
| `ledger-openapi.yaml` | 2-payment-ledger-fraud-detection | 1-ai-agent-llm-gateway (tools), Prism mock | Fri 11 Dec (v0.1) |
| `risk-openapi.yaml` | risk service (inside project A) | ledger service | Fri 11 Dec (v0.1) |
| `vector_index.py` (`VectorIndex` protocol) | 1-ai-agent-llm-gateway | pgvector adapter now, C++ engine later (optional) | January |
| `events/*.json` (Kafka event schemas) | project A | outbox consumers | January |
