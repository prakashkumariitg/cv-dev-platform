# 1. Contract-first API design for the ledger and risk service

Date: 2026-12-11
Status: accepted

## Context
I am building two projects in parallel: a payment ledger with fraud scoring, and an AI support agent that calls the
ledger's API. Without an agreed API, the agent would have to wait until the real ledger exists, and any change to the
ledger would silently break the agent. Writing the OpenAPI contracts first lets the agent be built today against a Prism
mock (port 4010) that returns the same shapes the real ledger must return later. It also forced design decisions early,
while they were cheap to change: how a held transfer is represented, and how the AI is stopped from confirming its own
actions. The linter even caught invalid example IDs before any code depended on them.

## Decision
- **`Idempotency-Key` on every POST.** The server stores the first response for each key for 24 hours. A retry with the
  same key and body returns that saved response with `Idempotent-Replayed: true` instead of moving money again; the same
  key with a different body is rejected (`422 idempotency_key_reused`). This makes retries after timeouts safe.
- **Money as integer paise** (`12550` = ₹125.50). Floating-point numbers cannot represent most decimals exactly, so
  rounding errors would build up and the books would stop balancing. Integers are exact.
- **A transfer always returns `201`, with `status` = `posted`, `held` or `blocked`, plus a `risk` object.** The request
  itself succeeded in every case; the fraud outcome is a business result, not an error. The `risk.reasons` list gives the
  agent plain-language explanations it can show the user.
- **Action intents: the agent requests, only a human confirms.** The agent's token has `intents:create` but never
  `intents:confirm`, and the confirmation summary is written by the ledger, not the LLM. Even a prompt-injected agent
  cannot open a dispute by itself, because the server enforces the rule, not the prompt.
- **One error format (RFC 9457 problem details) with a stable `code`.** Programs react to the code (for example
  `insufficient_funds` means don't retry), and people read `detail`. The agent never has to parse error text.

## Consequences
- **Easier:** the agent and ledger can be built independently; the mock rejects invalid requests (missing key, decimal
  amounts, no token), so client bugs show up immediately; CI lints the contracts so a broken contract cannot be merged.
- **Costs:** every client must generate and store idempotency keys; the ledger must store responses and handle
  concurrent requests with the same key; changing a contract now means bumping its version and updating both sides.
- **Risk:** the real ledger could drift from the contract. Later, contract tests (Schemathesis) will check the real
  server against the same OpenAPI file.
