# ADR 0003: Keep Audit Events Separate From Revisions

## Status

Accepted

## Context

BeliefDB already has `belief_revisions`, which record algorithmic decisions. That table is not the same as an operational audit log.

Revisions answer:

```text
Which belief revision decision was made, and why?
```

Audit events answer:

```text
What important write-path event happened in the system?
```

## Decision

Add `belief_audit_events` as a separate table.

Examples:

- `BELIEF_CREATED`
- `BELIEF_REINFORCED`
- `BELIEF_SUPERSEDED`
- `CONTRADICTION_RECORDED`
- `CANDIDATE_REJECTED`
- `CONFLICT_RESOLVED`

## Consequences

Benefits:

- Clear operational trace.
- Useful for debugging and demos.
- Natural foundation for future event-sourced projections.
- Does not overload revision records with non-algorithmic events.

Tradeoffs:

- More writes per ingestion transaction.
- More storage growth.
- Requires retention and partitioning strategy at scale.
