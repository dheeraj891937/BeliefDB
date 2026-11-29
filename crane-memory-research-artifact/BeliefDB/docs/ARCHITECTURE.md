# BeliefDB Architecture

## 1. Complete Architecture

BeliefDB uses a layered backend architecture:

```text
Client / AI Assistant
        |
        v
REST API Controllers
        |
        v
Application Services
        |
        +--> Belief Parser
        +--> Belief Revision Engine
        +--> Explainability Engine
        +--> Query Engine
        |
        v
Repositories / Specifications
        |
        v
PostgreSQL + Flyway
```

The core write path is not `create/update/delete`. It is `ingest evidence -> parse candidate belief -> compare active beliefs -> decide revision action -> persist audit trail`.

## 2. Folder Structure

```text
.
├── src/main/java/com/beliefdb
├── src/main/resources/db/migration
├── src/test/java/com/beliefdb
├── docs
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## 3. Package Structure

```text
api              HTTP boundary, DTOs, exception mapping
config           OpenAPI and app properties
domain           JPA entities and enums
explainability   explanation assembly
parser           statement-to-belief extraction
query            dynamic filtering specifications
repository       Spring Data persistence interfaces
revision         algorithms and relation semantics
security         JWT authentication
service          transactional orchestration
```

## 4. ER Diagram

```mermaid
erDiagram
    BELIEFS ||--o{ BELIEF_EVIDENCE : has
    BELIEFS ||--o{ BELIEF_REVISIONS : records
    BELIEFS ||--o{ BELIEF_AUDIT_EVENTS : audits
    BELIEFS ||--o{ BELIEFS : parent
    BELIEFS ||--o{ BELIEF_CONFLICTS : conflict_a
    BELIEFS ||--o{ BELIEF_CONFLICTS : conflict_b

    BELIEFS {
        uuid id PK
        varchar entity_id
        varchar entity_type
        varchar relation
        text value
        varchar normalized_value
        double confidence
        varchar status
        varchar belief_type
        text evidence_summary
        varchar conversation_id
        text source_statement
        int revision_count
        uuid parent_belief_id FK
        timestamptz valid_from
        timestamptz valid_to
        bigint version
        timestamptz created_at
        timestamptz updated_at
    }

    BELIEF_EVIDENCE {
        uuid id PK
        uuid belief_id FK
        varchar conversation_id
        text statement
        varchar polarity
        double confidence_impact
        timestamptz observed_at
    }

    BELIEF_REVISIONS {
        uuid id PK
        uuid belief_id FK
        uuid previous_belief_id FK
        varchar action
        varchar strategy
        double previous_confidence
        double new_confidence
        text reason
    }

    BELIEF_CONFLICTS {
        uuid id PK
        uuid belief_a_id FK
        uuid belief_b_id FK
        varchar status
        text reason
        timestamptz resolved_at
    }

    BELIEF_AUDIT_EVENTS {
        uuid id PK
        uuid belief_id FK
        varchar event_type
        varchar actor
        text summary
        text metadata_json
    }
```

## 5. Normalization

The schema is normalized around four concepts:

- `beliefs`: current and historical claims.
- `belief_evidence`: supporting or contradicting conversation evidence.
- `belief_revisions`: algorithm decisions and confidence transitions.
- `belief_conflicts`: unresolved or resolved contradictions between beliefs.
- `belief_audit_events`: operational trace of important write-path events.

Evidence is not embedded in the belief row because one belief can be supported or contradicted by many conversations. Revisions are separate because algorithmic decisions are audit events, not belief attributes.

## 6. Indexes and Constraints

Implemented in `V1__initial_beliefdb_schema.sql`:

- `idx_beliefs_entity_relation_status` for active belief lookup during revision.
- `idx_beliefs_entity_updated` for entity memory views.
- `idx_beliefs_confidence` for confidence filtering.
- `idx_beliefs_valid_time` for temporal analysis.
- `idx_belief_conflicts_status_created` for conflict dashboard queries.
- FK constraints across beliefs, evidence, revisions, and conflicts.
- CHECK constraints for confidence ranges, enum values, self-conflicts, and temporal validity.

## 7. UML Class Diagram

```mermaid
classDiagram
    class Belief {
        UUID id
        String entityId
        String relation
        String value
        double confidence
        BeliefStatus status
        BeliefType beliefType
        Belief parentBelief
        reinforce()
        archive()
    }

    class BeliefEvidence
    class BeliefRevision
    class BeliefConflict

    class BeliefParser {
        <<interface>>
        parse(command) ParsedBelief
    }

    class HeuristicBeliefParser
    class BeliefRevisionEngine

    class RevisionStrategy {
        <<interface>>
        decide(existing, candidate, context) RevisionDecision
    }

    class RecencyRevisionStrategy
    class ConfidenceRevisionStrategy
    class WeightedRevisionStrategy
    class RevisionStrategyFactory

    Belief "1" <-- "many" BeliefEvidence
    Belief "1" <-- "many" BeliefRevision
    Belief "1" <-- "many" BeliefConflict
    BeliefParser <|.. HeuristicBeliefParser
    RevisionStrategy <|.. RecencyRevisionStrategy
    RevisionStrategy <|.. ConfidenceRevisionStrategy
    RevisionStrategy <|.. WeightedRevisionStrategy
    BeliefRevisionEngine --> RevisionStrategyFactory
    RevisionStrategyFactory --> RevisionStrategy
```

## 8. Ingestion Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant API as BeliefController
    participant Service as BeliefIngestionService
    participant Parser as BeliefParser
    participant Engine as BeliefRevisionEngine
    participant Strategy as RevisionStrategy
    participant DB as PostgreSQL

    Client->>API: POST /beliefs/ingest
    API->>Service: ingest(command, strategy)
    Service->>Parser: parse(statement)
    Parser-->>Service: ParsedBelief
    Service->>Engine: revise(parsedBelief)
    Engine->>DB: load active related beliefs
    Engine->>Strategy: decide(existing, candidate)
    Strategy-->>Engine: RevisionDecision
    Engine->>DB: persist belief/evidence/revision/conflict
    Engine-->>API: RevisionResult
    API-->>Client: IngestBeliefResponse
```

## 9. Explainability Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant API as BeliefController
    participant Explain as ExplainabilityService
    participant DB as Repositories

    Client->>API: GET /beliefs/explain/{id}
    API->>Explain: explain(id)
    Explain->>DB: get belief
    Explain->>DB: get evidence
    Explain->>DB: get revisions
    Explain->>DB: get conflicts
    Explain-->>API: ExplanationResponse
    API-->>Client: answer + evidence + revision history
```

## 10. Database Schema

The authoritative schema is Flyway migration:

```text
src/main/resources/db/migration/V1__initial_beliefdb_schema.sql
```

Important design choices:

- UUID primary keys for globally unique belief identity.
- `parent_belief_id` for revision chains.
- `valid_from` and `valid_to` for temporal truth modeling.
- `version` for optimistic locking.
- Contradictions are explicit rows, not implicit status strings.

## 11. REST API Specification

The OpenAPI document is generated by Springdoc at:

```text
/v3/api-docs
/swagger-ui/index.html
```

Core endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/beliefs/ingest` | Parse and revise a belief from natural language |
| POST | `/api/v1/beliefs/ingest/batch` | Ingest multiple conversation statements |
| GET | `/api/v1/beliefs` | Search beliefs with filters |
| GET | `/api/v1/beliefs/{beliefId}` | Return one belief |
| GET | `/api/v1/beliefs/history/{beliefId}` | Return temporal revision chain |
| GET | `/api/v1/beliefs/conflicts` | Return open/resolved contradictions |
| POST | `/api/v1/beliefs/conflicts/{conflictId}/resolve` | Manually resolve an open contradiction |
| GET | `/api/v1/beliefs/entity/{entityId}` | Return all beliefs for an entity |
| GET | `/api/v1/beliefs/entity/{entityId}/as-of` | Return temporal memory as of a timestamp |
| GET | `/api/v1/beliefs/explain/{beliefId}` | Explain why a belief exists |
| GET | `/api/v1/beliefs/{beliefId}/audit` | Return operational audit events for a belief |
| GET | `/api/v1/beliefs/stats` | Return memory store health metrics |
| POST | `/api/v1/auth/dev-token` | Generate local HMAC JWT for development |

## 12. Design Patterns

- Strategy: `RevisionStrategy` supports recency, confidence, and weighted algorithms.
- Factory: `RevisionStrategyFactory` resolves algorithms at runtime.
- Repository: Spring Data repositories isolate persistence.
- Specification: `BeliefSpecifications` implements dynamic query filtering.
- Builder: `Belief.builder()` keeps entity construction readable.
- Layered Architecture: controllers, services, domain, repositories are separated.

Patterns deliberately not used yet:

- Observer/Event Bus: useful when adding async projections, but premature now.
- Command objects everywhere: only parser input currently benefits from command semantics.
- Decorator: useful later for confidence calibration or parser ensembles.

## 13. Algorithms

### Recency Strategy

Recent evidence can supersede older exclusive beliefs, especially when correction cues appear.

Example:

```text
Old: lives_in = Hyderabad, confidence 0.91
New: "I moved to Bangalore.", confidence 0.88
Decision: SUPERSEDE_EXISTING
```

### Confidence Strategy

New evidence must exceed the old confidence by a configured margin. Weak contradictions can be rejected.

### Weighted Strategy

Combines confidence, belief age decay, and correction cues:

```text
candidateScore = incomingConfidence + correctionBonus
existingScore = existingConfidence * recencyDecay(age)
```

This is the recommended default because it captures both evidence strength and temporal drift.

### Manual Conflict Resolution

Some contradictions should not be resolved automatically. BeliefDB supports a manual resolution path:

```text
open conflict -> choose winning belief -> activate winner -> archive loser -> write RESOLVE_CONFLICT revision
```

If no winner is supplied, the current implementation chooses the higher-confidence side.

## 14. Testing Strategy

Current tests:

- Parser unit tests.
- Revision strategy unit tests.
- Relation contradiction unit tests.
- Conflict resolution service tests.
- Controller API tests.
- Conditional Testcontainers repository test.

Target test suite:

- 80%+ line coverage using JaCoCo.
- Unit tests for every revision strategy.
- Service tests with mocked repositories.
- API tests using MockMvc.
- Repository tests using Testcontainers PostgreSQL.
- Migration verification in CI.
- Property-based tests for contradiction invariants.

## 15. Docker Setup

`docker-compose.yml` starts:

- PostgreSQL 16
- BeliefDB API

Local defaults:

```text
database: beliefdb
username: beliefdb
password: beliefdb
```

## 16. CI/CD Pipeline

`.github/workflows/ci.yml` runs:

- Java 21 setup
- Gradle cache
- PostgreSQL service
- `./gradlew clean test jacocoTestReport`

Next production step:

- Add Docker image build.
- Add vulnerability scan.
- Publish image to GitHub Container Registry.
- Add migration drift checks.

## 17. Development Roadmap

### Weeks 1-2

- Finish core schema and revision engine.
- Add service and API tests.
- Harden parser edge cases.

### Weeks 3-4

- Add Bayesian revision strategy.
- Add event table for immutable audit log.
- Add pagination and sorting polish.
- Add conflict resolution endpoint.

### Weeks 5-6

- Add conversation ingestion batch API.
- Add parser confidence calibration tests.
- Add dashboard endpoints for timeline/confidence graphs.

### Weeks 7-8

- Add React TypeScript visualization.
- Add load tests with k6 or Gatling.
- Add architecture decision records.
- Polish README, diagrams, demo script, and interview narrative.

## 18. Future Extensions

- AGM belief revision implementation.
- Bayesian confidence updater.
- Embedding-backed evidence retrieval.
- Event sourcing projection for audit trails.
- Multi-tenant isolation.
- Conflict resolution workflow.
- Graph projection for entity-relation exploration.
- Streaming ingestion from conversation logs.
- Parser plug-in for LLM extraction.
- Temporal query language: `AS OF timestamp`.

## 19. README Structure

Recommended final README:

```text
1. Problem
2. Why static memory fails
3. BeliefDB abstraction
4. Demo
5. Architecture
6. Data model
7. Revision algorithms
8. REST API
9. Testing
10. Running locally
11. Roadmap
12. Interview discussion guide
```

## 20. Google Interview Talking Points

- BeliefDB is a domain-specific database abstraction, not a CRUD service.
- The hard problem is not storing rows; it is preserving contradictory, temporal, explainable state.
- The revision engine isolates algorithmic policy from persistence.
- The schema is designed for auditability and query performance.
- The parser is intentionally replaceable; the project avoids coupling model extraction to storage semantics.
- The design supports scientific extension: different revision algorithms can be compared empirically.
- The project has clear scalability paths: partition by tenant/entity, add event sourcing, add async projections, cache active belief views, and introduce read replicas.
- The API is query-oriented and explanation-oriented, which makes it useful as an AI memory layer.

## System Design Discussion Prompts

- How should BeliefDB scale to millions of users and billions of evidence rows?
- Should conflict detection be synchronous or asynchronous?
- How would you add multi-tenant isolation?
- How would you make parser confidence statistically calibrated?
- How should old beliefs decay?
- How should BeliefDB expose temporal queries?
- What is the difference between a contradiction and a supersession?
- How would you evaluate a memory system objectively?
