#!/usr/bin/env sh
# From an EMPTY folder: clone the three repos side by side and run the end-to-end demo.
#   sh run.sh            (needs git, Docker with compose v2, and Ollama with qwen3:4b on this machine)
set -eu
clone() { [ -d "$2" ] || git clone --depth 1 "https://github.com/prakashkumariitg/$1.git" "$2"; }
clone cv-dev-platform 0-dev-platform
clone ai-agent-llm-gateway 1-ai-agent-llm-gateway
clone payment-ledger-fraud-detection 2-payment-ledger-fraud-detection
status=0
docker compose -f 0-dev-platform/demo/docker-compose.yml up --build --exit-code-from demo || status=$?
docker compose -f 0-dev-platform/demo/docker-compose.yml down -v
exit $status
