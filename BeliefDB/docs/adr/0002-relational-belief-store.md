# ADR 0002: Use PostgreSQL As The First Belief Store

## Status

Accepted

## Context

BeliefDB could be implemented using documents, graphs, vectors, or event streams. The project goal, however, is to demonstrate database design, explainability, and rigorous software architecture in a single-engineer scope.

## Decision

Use PostgreSQL with normalized tables:

- `beliefs`
- `belief_evidence`
- `belief_revisions`
- `belief_conflicts`

Use Flyway for migrations and Spring Data JPA for persistence.

## Consequences

Benefits:

- Strong consistency for revision transactions.
- Foreign keys preserve explainability relationships.
- Indexes support query-oriented API design.
- Works well with Testcontainers and CI.

Tradeoffs:

- Graph traversal is manual.
- Large-scale evidence search may need projections or vector search later.
- Heavy write volumes may eventually require partitioning or event sourcing.
