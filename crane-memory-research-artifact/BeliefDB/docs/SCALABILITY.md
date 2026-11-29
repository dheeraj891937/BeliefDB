# Scalability Plan

## Expected Access Patterns

Write path:

```text
conversation statement -> parse -> active belief lookup -> revision transaction
```

Read paths:

- active memory by entity
- belief explanation
- conflict dashboard
- temporal as-of memory
- audit trail

## First Bottleneck

The first likely bottleneck is evidence/audit growth, not active belief lookup. A power user may have thousands of beliefs but millions of evidence/audit rows over time.

## Scaling By Stage

### Stage 1: Single PostgreSQL Instance

- Proper indexes.
- Connection pool tuning.
- Pagination.
- Batch ingestion.

### Stage 2: Read Scaling

- Read replicas for explainability and history queries.
- Cache active entity memory in Redis.
- Materialized view for conflict dashboard.

### Stage 3: Write Scaling

- Add `tenant_id`.
- Partition evidence and audit events by tenant/time.
- Use async projection workers for dashboards.
- Keep synchronous writes limited to source-of-truth tables.

### Stage 4: Research/AI Scale

- Add vector retrieval for evidence search.
- Build graph projection for entity-relation exploration.
- Add offline confidence calibration jobs.
- Add evaluation harness for revision strategies.

## Consistency Model

Belief ingestion should remain strongly consistent for one entity/relation pair. Losing a revision or conflict record would break explainability. Dashboard projections can be eventually consistent.

## Partitioning Key

Recommended first key:

```text
tenant_id, entity_id
```

This keeps the active memory hot path local and allows tenant-level deletion/export.
