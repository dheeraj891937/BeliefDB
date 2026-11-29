# Testing Strategy

## Target

Aim for 80%+ coverage, but prioritize behavioral risk over raw line coverage.

## Test Pyramid

### Unit Tests

Fast tests for deterministic logic:

- parser classification
- relation contradiction semantics
- revision strategy decisions
- conflict resolution service
- JWT signing and validation

### Service Tests

Mock repository dependencies and verify transactional orchestration:

- create new belief
- reinforce existing belief
- supersede active belief
- record contradiction
- reject weak candidate
- resolve conflict
- write audit events

### Repository Tests

Use Testcontainers PostgreSQL:

- Flyway migration boots cleanly.
- indexes and constraints are compatible with JPA.
- temporal as-of query behaves correctly.
- active relation lookup behaves correctly.

### API Tests

Use MockMvc:

- ingestion endpoint
- batch ingestion
- search filters
- conflict resolution
- explainability
- audit events
- validation errors

### End-To-End Smoke Test

Run:

```bash
docker compose up --build
scripts/smoke-test.sh
```

## Coverage Gaps To Fill Next

- `BeliefRevisionEngine` service-level tests.
- `ExplainabilityService` tests.
- `JwtService` tests.
- `BeliefStatsService` tests.
- API tests for all read endpoints.
- Testcontainers test for conflict and audit persistence.
