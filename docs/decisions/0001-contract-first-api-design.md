# 1. Contract-first API design for the ledger and risk service

Date: 2026-12-11
Status: accepted

<!-- Write each section in your own words: 2–4 sentences each. Delete these comments when done. -->

## Context
<!-- Why did we write the API contracts before any code? What problem does that solve for building two projects in parallel? -->

## Decision
<!-- List the key choices and one reason for each:
     - Idempotency-Key on every POST (and what a replay returns)
     - money as integer paise
     - transfers always return 201 with status posted / held / blocked
     - action intents: the agent requests, only a human confirms
     - RFC 9457 errors with a stable code -->

## Consequences
<!-- What does this make easier? What does it cost or make harder? (e.g. every client must generate keys; the server must store responses) -->
