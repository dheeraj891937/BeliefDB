#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8080}"
ENTITY_ID="${ENTITY_ID:-demo-user}"

echo "BeliefDB demo against ${BASE_URL}"

echo
echo "1. Ingest initial preference"
curl -sS -X POST "${BASE_URL}/api/v1/beliefs/ingest" \
  -H "Content-Type: application/json" \
  -d "{
    \"statement\": \"I like Java.\",
    \"entityId\": \"${ENTITY_ID}\",
    \"conversationId\": \"conv-001\",
    \"strategy\": \"WEIGHTED\"
  }"

echo
echo
echo "2. Ingest correction"
curl -sS -X POST "${BASE_URL}/api/v1/beliefs/ingest" \
  -H "Content-Type: application/json" \
  -d "{
    \"statement\": \"Actually Rust is my favorite.\",
    \"entityId\": \"${ENTITY_ID}\",
    \"conversationId\": \"conv-002\",
    \"strategy\": \"WEIGHTED\"
  }"

echo
echo
echo "3. Ingest uncertain future intent"
curl -sS -X POST "${BASE_URL}/api/v1/beliefs/ingest" \
  -H "Content-Type: application/json" \
  -d "{
    \"statement\": \"I may move to Germany next year.\",
    \"entityId\": \"${ENTITY_ID}\",
    \"conversationId\": \"conv-003\",
    \"strategy\": \"WEIGHTED\"
  }"

echo
echo
echo "4. Query entity memory"
curl -sS "${BASE_URL}/api/v1/beliefs/entity/${ENTITY_ID}"

echo
echo
echo "5. Query open conflicts"
curl -sS "${BASE_URL}/api/v1/beliefs/conflicts"

echo
echo
echo "6. Query stats"
curl -sS "${BASE_URL}/api/v1/beliefs/stats"

echo
