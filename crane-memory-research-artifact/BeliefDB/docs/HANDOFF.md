# BeliefDB Handoff

This file is written for the next development session.

For the clearest future checklist, start with [NEXT_STEPS.md](NEXT_STEPS.md).

## Current State

BeliefDB has a Spring Boot backend scaffold with a real domain model and algorithmic ingestion path:

```text
statement -> parser -> candidate belief -> revision strategy -> persisted belief/evidence/revision/conflict
```

Implemented:

- PostgreSQL schema through Flyway.
- JPA entities for beliefs, evidence, revisions, conflicts.
- Heuristic parser for facts, opinions, uncertainty, intentions, and hypotheticals.
- Revision strategies: recency, confidence, weighted.
- Manual conflict resolution.
- REST APIs for ingestion, batch ingestion, search, history, conflicts, explainability, stats, and temporal memory.
- JWT development token endpoint.
- Docker Compose and GitHub Actions.
- Unit tests and Testcontainers-ready repository tests.

## First Commands To Run Later

```bash
GRADLE_USER_HOME=.gradle-user-home ./gradlew clean test --no-daemon
```

If tests compile:

```bash
docker compose up --build
scripts/demo-beliefdb.sh
```

If wrapper download fails, install Gradle locally or let IntelliJ import the project and resolve the wrapper.

## First Things To Fix After Build Runs

1. Fix any compile issues from dependency version mismatches.
2. Run all unit tests.
3. Run `RUN_TESTCONTAINERS=true ./gradlew test`.
4. Start Docker Compose and verify Swagger.
5. Add missing API integration tests for:
   - batch ingestion
   - conflict resolution
   - explainability
   - temporal `as-of` query

## Highest-Value Next Features

1. Conflict resolution endpoint that can also merge beliefs instead of choosing one winner.
2. Event-sourced audit log table for immutable append-only memory events.
3. Bayesian revision strategy.
4. Parser adapter interface for LLM extraction.
5. React timeline dashboard.
6. Load testing with k6 or Gatling.

## Known Limitations

- Parser is heuristic and intentionally simple.
- Contradiction semantics cover a few relation families only.
- Confidence scores are not statistically calibrated yet.
- Multi-tenancy is not implemented.
- No production-grade OAuth/OIDC integration yet.
- No async projection layer yet.

## Demo Narrative

Use this sequence:

1. Ingest: `I like Java.`
2. Ingest: `Actually Rust is my favorite.`
3. Explain the Rust belief.
4. Show the Java belief is historical instead of deleted.
5. Ingest uncertain/hypothetical belief: `I may move to Germany next year.`
6. Query entity memory.
7. Query stats.

The point is to show that BeliefDB does not overwrite memory. It preserves evolution.
