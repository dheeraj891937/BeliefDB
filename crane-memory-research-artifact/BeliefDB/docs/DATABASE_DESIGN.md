# Database Design

## Source Of Truth

The authoritative schema is:

```text
src/main/resources/db/migration/V1__initial_beliefdb_schema.sql
```

## Tables

### beliefs

Stores current and historical belief records.

Important columns:

- `entity_id`: user or external entity the belief is about.
- `relation`: normalized relationship name, such as `lives_in`.
- `value`: belief object/value.
- `normalized_value`: comparison key for contradiction detection.
- `confidence`: bounded probability-like score.
- `status`: `ACTIVE`, `ARCHIVED`, `CONFLICTING`, or `REJECTED`.
- `belief_type`: `FACT`, `OPINION`, `UNCERTAIN`, `INTENTION`, or `HYPOTHETICAL`.
- `parent_belief_id`: revision lineage.
- `valid_from`, `valid_to`: temporal validity interval.

### belief_evidence

Stores conversation statements that support or contradict beliefs.

### belief_revisions

Stores algorithmic decisions. This table answers:

- what changed
- which algorithm made the decision
- what confidence changed from/to
- why the decision was made

### belief_conflicts

Stores explicit contradictions. Conflicts can remain open or be resolved manually.

### belief_audit_events

Stores operational write-path events. This is useful for debugging, analytics, and future event-sourced projections.

## Normalization

Beliefs, evidence, revisions, conflicts, and audit events are separate because they represent different entities:

- Evidence is observed input.
- A belief is interpreted state.
- A revision is an algorithmic decision.
- A conflict is a relationship between two beliefs.
- An audit event is an operational event.

This avoids mixing facts, provenance, and algorithmic metadata in one wide table.

## Index Strategy

Hot path:

```text
entity_id + relation + status
```

This supports active belief lookup during ingestion.

Other indexes:

- `entity_id + updated_at` for entity memory.
- `confidence` for filtering.
- `valid_from + valid_to` for temporal queries.
- conflict `status + created_at` for dashboards.
- evidence/revision/audit `belief_id + created_at` for explainability.

## Scaling Plan

For larger deployments:

1. Add `tenant_id` to every table.
2. Partition high-volume evidence and audit tables by tenant or time.
3. Keep active beliefs in a hot projection table.
4. Move archived evidence to cheaper storage.
5. Add read replicas for explainability and history queries.
6. Add async event consumers for dashboards and analytics.
