#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8080}"

curl -fsS "${BASE_URL}/actuator/health" >/dev/null

RESPONSE="$(curl -fsS -X POST "${BASE_URL}/api/v1/beliefs/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "I live in Hyderabad.",
    "entityId": "smoke-user",
    "conversationId": "smoke-001",
    "strategy": "WEIGHTED"
  }')"

echo "${RESPONSE}" | grep -q '"action"'
curl -fsS "${BASE_URL}/api/v1/beliefs/entity/smoke-user" | grep -q "smoke-user"

echo "Smoke test passed."
