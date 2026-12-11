#!/usr/bin/env bash
# Checks that the Prism mocks serve the contracts and enforce them. Run after `docker compose up -d --wait`.
set -euo pipefail
L=http://localhost:4010; R=http://localhost:4011
AUTH="Authorization: Bearer dev-token"; JSON="Content-Type: application/json"
BODY='{"source_account_id":"acc_01JF8Q2Z7X3M9K4T6V5B1N0C2D","destination_account_id":"acc_01JF8Q3A1B2C3D4E5F6G7H8J9K","amount":12550,"currency":"INR"}'

# Prism can take a few seconds to load a spec.
for _ in $(seq 1 30); do curl -s -o /dev/null "$R/healthz" && curl -s -o /dev/null "$L/v1/accounts/x" && curl -s -o /dev/null http://localhost:8081/ && break; sleep 1; done

expect() { # expect <name> <wanted-code> <curl args...>
  local name=$1 want=$2; shift 2
  local got; got=$(curl -s -o /dev/null -w "%{http_code}" "$@")
  if [ "$got" = "$want" ]; then echo "PASS $name ($got)"; else echo "FAIL $name: wanted $want, got $got"; exit 1; fi
}

expect "get transfer"                 200 -H "$AUTH" "$L/v1/transfers/trf_01JF8R0P9Q8R7S6T5V4W3X2Y1Z"
expect "no token -> 401"              401 "$L/v1/transfers/trf_01JF8R0P9Q8R7S6T5V4W3X2Y1Z"
expect "missing Idempotency-Key"      422 -X POST -H "$AUTH" -H "$JSON" -d "$BODY" "$L/v1/transfers"
expect "create transfer"              201 -X POST -H "$AUTH" -H "$JSON" -H "Idempotency-Key: 5f1c7a2e-8d4b-4c1e-9a3f-2b6d0e7c9f11" -d "$BODY" "$L/v1/transfers"
expect "decimal amount rejected"      422 -X POST -H "$AUTH" -H "$JSON" -H "Idempotency-Key: 7a2c9e1f-0b3d-4e5f-8a6b-1c2d3e4f5a6b" -d "${BODY/12550/125.50}" "$L/v1/transfers"
expect "risk score"                   200 -X POST -H "$JSON" -d '{"transfer_id":"trf_01JF8R0P9Q8R7S6T5V4W3X2Y1Z","source_account_id":"acc_01JF8Q2Z7X3M9K4T6V5B1N0C2D","destination_account_id":"acc_01JF8Q3A1B2C3D4E5F6G7H8J9K","amount":12550,"currency":"INR","requested_at":"2026-12-11T10:15:30Z"}' "$R/v1/score"
expect "swagger ui page"             200 "http://localhost:8081/"
expect "swagger ui serves ledger spec" 200 "http://localhost:8081/specs/ledger-openapi.yaml"
echo "OK: mocks serve and enforce the contracts; API docs are up"
