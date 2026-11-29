# BeliefDB

BeliefDB is a Spring Boot backend for storing evolving conversational AI beliefs instead of static facts. It models confidence, contradiction, temporal validity, revision history, and explainability as first-class database concepts.

This is designed as a flagship backend systems project: not a CRUD app, not a chatbot, and not a vector-store wrapper. The core engineering problem is belief revision.

## Quick Start

```bash
docker compose up --build
```

Swagger UI:

```text
http://localhost:8080/swagger-ui/index.html
```

Ingest a belief:

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/ingest \
  -H 'Content-Type: application/json' \
  -d '{
    "statement": "I like Java.",
    "entityId": "user-123",
    "conversationId": "conv-1",
    "strategy": "WEIGHTED"
  }'
```

Revise it:

```bash
curl -X POST http://localhost:8080/api/v1/beliefs/ingest \
  -H 'Content-Type: application/json' \
  -d '{
    "statement": "Actually Rust is my favorite.",
    "entityId": "user-123",
    "conversationId": "conv-2",
    "strategy": "WEIGHTED"
  }'
```

## Core Idea

Traditional AI memory stores text, vectors, or summaries. BeliefDB stores claims as temporal, explainable records:

- What does the system believe?
- Why does it believe it?
- Which statement created the belief?
- Which evidence supports or contradicts it?
- What changed over time?
- Which algorithm accepted, rejected, or archived the belief?

## Modules

- Belief Parser: deterministic parser that converts natural-language statements into structured candidate beliefs.
- Belief Store: normalized PostgreSQL schema for beliefs, evidence, revisions, and conflicts.
- Belief Revision Engine: Strategy-based algorithms for recency, confidence, and weighted revision.
- Belief Query Engine: REST endpoints with filtering, history, conflict, and entity views.
- Explainability Engine: evidence-backed explanations for every belief.
- Conflict Resolution: manual resolution workflow for contradictions that should not be silently overwritten.
- Grounding Engine: two-perspective ledger (agent world model vs. model of the human), divergence detection, and a cost-aware policy that decides when a belief gap is worth interrupting the human (ask / tell / confirm / stay silent). See [docs/GROUNDING.md](docs/GROUNDING.md).

## Tech Stack

- Java 21
- Spring Boot 3
- Spring Data JPA
- PostgreSQL
- Flyway
- Spring Security JWT
- OpenAPI / Swagger
- Gradle
- JUnit 5
- Mockito-ready Spring tests
- Testcontainers-ready repository test
- Docker Compose
- GitHub Actions

## Project Layout

```text
src/main/java/com/beliefdb
  api/              REST controllers and DTOs
  config/           application and OpenAPI configuration
  domain/           JPA entities, enums, temporal belief model
  explainability/   explanation service
  parser/           parser interface and heuristic implementation
  query/            specifications and search criteria
  repository/       Spring Data repositories
  revision/         Strategy pattern revision algorithms
  security/         HMAC JWT support
  service/          transactional application services
src/main/resources/db/migration
  V1__initial_beliefdb_schema.sql
docs/
  ARCHITECTURE.md
```

## REST API

```text
POST /api/v1/beliefs/ingest
POST /api/v1/beliefs/ingest/batch
GET  /api/v1/beliefs
GET  /api/v1/beliefs/{beliefId}
GET  /api/v1/beliefs/history/{beliefId}
GET  /api/v1/beliefs/conflicts
POST /api/v1/beliefs/conflicts/{conflictId}/resolve
GET  /api/v1/beliefs/entity/{entityId}
GET  /api/v1/beliefs/entity/{entityId}/as-of?at=...
GET  /api/v1/beliefs/explain/{beliefId}
GET  /api/v1/beliefs/{beliefId}/audit
GET  /api/v1/beliefs/stats
POST /api/v1/auth/dev-token

POST /api/v1/grounding/scan/{entityId}
GET  /api/v1/grounding/divergences?entityId=...
POST /api/v1/grounding/plan/{entityId}
GET  /api/v1/grounding/acts?entityId=...
POST /api/v1/grounding/acts/{actId}/outcome
GET  /api/v1/grounding/acts/{actId}/explain
```

Filtering supports entity, relation, status, belief type, minimum confidence, and created date bounds.

## Build

```bash
./gradlew clean test
```

Run conditional Testcontainers tests:

```bash
RUN_TESTCONTAINERS=true ./gradlew test
```

Run the local demo after `docker compose up --build`:

```bash
scripts/demo-beliefdb.sh
```

## Interview Positioning

BeliefDB is strongest when presented as a database abstraction and revision system:

- The domain model treats memory as temporal evidence, not text blobs.
- The central algorithm is pluggable and testable through Strategy.
- The schema is normalized and explainability-first.
- The API is intentionally query-oriented rather than CRUD-oriented.
- Future research paths include Bayesian update, AGM belief revision, event sourcing, graph projections, and hybrid vector retrieval.

Further reading:

- [Architecture](docs/ARCHITECTURE.md)
- [Code walkthrough](docs/CODE_WALKTHROUGH.md)
- [Database design](docs/DATABASE_DESIGN.md)
- [Testing strategy](docs/TESTING_STRATEGY.md)
- [Scalability plan](docs/SCALABILITY.md)
- [Research plan](docs/RESEARCH_PLAN.md)
- [Interview guide](docs/INTERVIEW_GUIDE.md)
- [Next steps](docs/NEXT_STEPS.md)
- [Handoff](docs/HANDOFF.md)
