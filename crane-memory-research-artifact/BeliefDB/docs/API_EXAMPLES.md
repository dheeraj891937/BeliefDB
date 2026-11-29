# API Examples

## Ingest A Belief

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "I like Java.",
    "entityId": "user-123",
    "conversationId": "conv-001",
    "strategy": "WEIGHTED"
  }'
```

## Ingest A Correction

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "Actually Rust is my favorite.",
    "entityId": "user-123",
    "conversationId": "conv-002",
    "strategy": "WEIGHTED"
  }'
```

## Batch Ingest Conversation Evidence

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/ingest/batch \
  -H "Content-Type: application/json" \
  -d '{
    "beliefs": [
      {
        "statement": "I live in Hyderabad.",
        "entityId": "user-123",
        "conversationId": "conv-003",
        "strategy": "WEIGHTED"
      },
      {
        "statement": "I may move to Germany next year.",
        "entityId": "user-123",
        "conversationId": "conv-004",
        "strategy": "WEIGHTED"
      }
    ]
  }'
```

## Query Beliefs

```bash
curl "http://localhost:8080/api/v1/beliefs?entityId=user-123&status=ACTIVE&minConfidence=0.6"
```

## Query Entity Memory

```bash
curl http://localhost:8080/api/v1/beliefs/entity/user-123
```

## Query Temporal Memory

```bash
curl "http://localhost:8080/api/v1/beliefs/entity/user-123/as-of?at=2026-07-24T00:00:00Z"
```

## Explain A Belief

```bash
curl http://localhost:8080/api/v1/beliefs/explain/{beliefId}
```

## Audit A Belief

```bash
curl http://localhost:8080/api/v1/beliefs/{beliefId}/audit
```

## List Open Conflicts

```bash
curl http://localhost:8080/api/v1/beliefs/conflicts
```

## Resolve A Conflict

If `winningBeliefId` is omitted, BeliefDB chooses the higher-confidence side.

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/conflicts/{conflictId}/resolve \
  -H "Content-Type: application/json" \
  -d '{
    "winningBeliefId": "00000000-0000-0000-0000-000000000000",
    "reason": "The user explicitly corrected this belief in a later conversation."
  }'
```

## Stats

```bash
curl http://localhost:8080/api/v1/beliefs/stats
```
