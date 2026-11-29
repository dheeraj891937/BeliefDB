# BeliefDB Code Walkthrough

Open this file when you want to understand what every file does and what each function/method is responsible for.

## How To Read The Codebase

Start in this order:

1. `src/main/java/com/policymatcher/Main.java`
2. `src/main/java/com/beliefdb/BeliefDbApplication.java`
3. `src/main/java/com/beliefdb/api/BeliefController.java`
4. `src/main/java/com/beliefdb/service/BeliefIngestionService.java`
5. `src/main/java/com/beliefdb/service/BeliefRevisionEngine.java`
6. `src/main/java/com/beliefdb/domain/Belief.java`
7. `src/main/resources/db/migration/V1__initial_beliefdb_schema.sql`

Main runtime flow:

```text
HTTP request
  -> Controller
  -> Service
  -> Parser / Revision Strategy / Query Logic
  -> Repository
  -> PostgreSQL
  -> DTO response
```

## Root Files

### `settings.gradle.kts`

Purpose: sets the Gradle root project name to `beliefdb`.

No functions.

### `build.gradle.kts`

Purpose: declares plugins, Java version, dependencies, test configuration, and JaCoCo reporting.

Important blocks:

- `plugins`: applies Java, Spring Boot, dependency management, and JaCoCo.
- `java`: configures Java 21 source/target compatibility.
- `repositories`: uses Maven Central.
- `dependencies`: Spring Boot, JPA, Security, Validation, Web, OpenAPI, Flyway, PostgreSQL, tests, Testcontainers.
- `tasks.withType<JavaCompile>`: enforces Java release 21.
- `tasks.test`: enables JUnit Platform and runs JaCoCo report afterward.
- `tasks.jacocoTestReport`: generates XML/HTML coverage reports.

### `Dockerfile`

Purpose: builds and runs BeliefDB as a container.

Stages:

- `build`: uses JDK 21, copies Gradle/project files, runs `./gradlew bootJar`.
- runtime stage: uses JRE 21, copies generated jar, exposes port `8080`, runs the jar.

### `docker-compose.yml`

Purpose: starts PostgreSQL and the API together.

Services:

- `postgres`: PostgreSQL 16 database with healthcheck and persisted volume.
- `api`: builds this project and connects to PostgreSQL.

### `.env.example`

Purpose: documents environment variables for datasource and security settings.

### `.github/workflows/ci.yml`

Purpose: GitHub Actions pipeline.

Steps:

- checkout code
- install Java 21
- start PostgreSQL service
- run `./gradlew clean test jacocoTestReport --no-daemon`

## Entry Points

### `src/main/java/com/policymatcher/Main.java`

Purpose: compatibility entrypoint from the original package.

Methods:

- `main(String[] args)`: starts Spring Boot by running `BeliefDbApplication`.

### `src/main/java/com/beliefdb/BeliefDbApplication.java`

Purpose: primary Spring Boot application class.

Annotations:

- `@SpringBootApplication`: enables auto-configuration, component scanning, and configuration.
- `@EnableConfigurationProperties(BeliefDbSecurityProperties.class)`: binds typed security configuration.

Methods:

- `main(String[] args)`: starts the Spring Boot application.

## API Layer

### `src/main/java/com/beliefdb/api/BeliefController.java`

Purpose: main REST controller for belief operations.

Injected dependencies:

- `BeliefIngestionService`: handles parsing and revision.
- `BeliefQueryService`: handles belief reads/search/history.
- `ExplainabilityService`: builds explanations.
- `ConflictResolutionService`: resolves conflicts.
- `BeliefStatsService`: returns system-level stats.
- `AuditLogService`: returns audit events.

Endpoints/methods:

- `ingest(IngestBeliefRequest request)`: `POST /api/v1/beliefs/ingest`; parses and revises one natural-language belief statement.
- `ingestBatch(BatchIngestBeliefRequest request)`: `POST /api/v1/beliefs/ingest/batch`; ingests multiple belief statements in order.
- `get(UUID beliefId)`: `GET /api/v1/beliefs/{beliefId}`; returns one belief by UUID.
- `search(...)`: `GET /api/v1/beliefs`; searches beliefs by entity, relation, status, type, confidence, and created-date range.
- `history(UUID beliefId)`: `GET /api/v1/beliefs/history/{beliefId}`; returns a belief revision chain.
- `conflicts(ConflictStatus status)`: `GET /api/v1/beliefs/conflicts`; returns open or resolved conflicts.
- `resolveConflict(UUID conflictId, ResolveConflictRequest request)`: `POST /api/v1/beliefs/conflicts/{conflictId}/resolve`; manually resolves a conflict.
- `byEntity(String entityId)`: `GET /api/v1/beliefs/entity/{entityId}`; returns all beliefs for an entity.
- `byEntityAsOf(String entityId, Instant at)`: `GET /api/v1/beliefs/entity/{entityId}/as-of`; returns temporal memory as of a timestamp.
- `explain(UUID beliefId)`: `GET /api/v1/beliefs/explain/{beliefId}`; returns why a belief exists.
- `audit(UUID beliefId)`: `GET /api/v1/beliefs/{beliefId}/audit`; returns operational audit events for a belief.
- `stats()`: `GET /api/v1/beliefs/stats`; returns count/confidence/conflict metrics.

### `src/main/java/com/beliefdb/api/AuthController.java`

Purpose: development JWT token endpoint.

Methods:

- `devToken(TokenRequest request)`: `POST /api/v1/auth/dev-token`; creates a signed HMAC JWT for local testing if the dev-token endpoint is enabled.

Nested records:

- `TokenRequest`: input containing `subject` and optional `ttlMinutes`.
- `TokenResponse`: output containing `token`.

### `src/main/java/com/beliefdb/api/ApiExceptionHandler.java`

Purpose: global REST exception mapper.

Methods:

- `handleNotFound(RuntimeException exception, HttpServletRequest request)`: maps `BeliefNotFoundException` and `ConflictNotFoundException` to HTTP 404.
- `handleBadRequest(Exception exception, HttpServletRequest request)`: maps validation and illegal argument failures to HTTP 400.
- `handleUnexpected(Exception exception, HttpServletRequest request)`: maps unexpected exceptions to HTTP 500.
- `error(HttpStatus status, String message, HttpServletRequest request)`: shared helper that builds `ErrorResponse`.

## API DTOs

Records automatically generate constructors, field accessors, `equals`, `hashCode`, and `toString`. Only explicit static methods are listed separately.

### `AuditEventResponse.java`

Purpose: response DTO for audit events.

Fields:

- `id`, `beliefId`, `eventType`, `actor`, `summary`, `metadataJson`, `createdAt`.

Methods:

- `from(BeliefAuditEvent event)`: converts a JPA audit event entity to an API response.

### `BatchIngestBeliefRequest.java`

Purpose: request DTO for batch ingestion.

Fields:

- `beliefs`: non-empty list of `IngestBeliefRequest`.

### `BatchIngestBeliefResponse.java`

Purpose: response DTO for batch ingestion.

Fields:

- `requested`, `succeeded`, `results`.

Methods:

- `from(int requested, List<IngestBeliefResponse> results)`: builds summary counts and result list.

### `BeliefResponse.java`

Purpose: response DTO for a belief.

Fields:

- `id`, `entityId`, `entityType`, `relation`, `value`, `confidence`, `status`, `beliefType`, `evidenceSummary`, `conversationId`, `sourceStatement`, `revisionCount`, `parentBeliefId`, `validFrom`, `validTo`, `createdAt`, `updatedAt`.

Methods:

- `from(Belief belief)`: converts `Belief` entity to API response without forcing lazy parent loading.

### `BeliefStatsResponse.java`

Purpose: response DTO for aggregate memory-store statistics.

Fields:

- `totalBeliefs`, `activeBeliefs`, `archivedBeliefs`, `conflictingBeliefs`, `rejectedBeliefs`, `openConflicts`, `averageConfidence`.

### `ConflictResponse.java`

Purpose: response DTO for belief conflicts.

Fields:

- `id`, `beliefAId`, `beliefBId`, `status`, `reason`, `resolvedAt`, `createdAt`.

Methods:

- `from(BeliefConflict conflict)`: converts conflict entity to response using direct side IDs.

### `ErrorResponse.java`

Purpose: standard API error payload.

Fields:

- `timestamp`, `status`, `error`, `message`, `path`.

### `EvidenceResponse.java`

Purpose: response DTO for supporting/contradicting evidence.

Fields:

- `id`, `conversationId`, `statement`, `polarity`, `confidenceImpact`, `observedAt`.

Methods:

- `from(BeliefEvidence evidence)`: converts evidence entity to response.

### `ExplanationResponse.java`

Purpose: explainability response for one belief.

Fields:

- `beliefId`, `answer`, `belief`, `previousBelief`, `confidence`, `evidence`, `revisions`, `conflicts`.

Methods:

- `from(Belief belief, List<BeliefEvidence> evidence, List<BeliefRevision> revisions, List<BeliefConflict> conflicts)`: assembles a complete explanation response.
- `buildAnswer(...)`: creates a human-readable one-paragraph explanation.

### `IngestBeliefRequest.java`

Purpose: request DTO for one natural-language belief statement.

Fields:

- `statement`, `entityId`, `entityType`, `conversationId`, `strategy`.

### `IngestBeliefResponse.java`

Purpose: response DTO for ingestion result.

Fields:

- `belief`, `action`, `strategy`, `message`.

Methods:

- `from(RevisionResult result)`: converts revision result to API response.

### `ResolveConflictRequest.java`

Purpose: request DTO for manual conflict resolution.

Fields:

- `winningBeliefId`: optional UUID of selected winner.
- `reason`: explanation for manual resolution.

### `ResolveConflictResponse.java`

Purpose: response DTO for manual conflict resolution.

Fields:

- `conflict`, `winner`, `archived`.

Methods:

- `from(ConflictResolutionService.ConflictResolutionResult result)`: converts service result to response.

### `RevisionResponse.java`

Purpose: response DTO for belief revision records.

Fields:

- `id`, `beliefId`, `previousBeliefId`, `action`, `strategy`, `previousConfidence`, `newConfidence`, `reason`, `createdAt`.

Methods:

- `from(BeliefRevision revision)`: converts revision entity to response.

## Configuration Layer

### `BeliefDbSecurityProperties.java`

Purpose: typed configuration for BeliefDB security.

Fields:

- `enabled`: whether API authentication is enforced.
- `devTokenEnabled`: whether local dev-token endpoint is enabled.
- `issuer`: JWT issuer.
- `sharedSecret`: HMAC signing secret.

Methods:

- compact canonical constructor: applies default issuer and default development secret if missing.

### `OpenApiConfig.java`

Purpose: Swagger/OpenAPI metadata.

Methods:

- `beliefDbOpenApi()`: returns an `OpenAPI` object with title, version, description, and license metadata.

## Domain Layer

### Enum Files

These files define stable states used by the database and APIs.

- `AuditEventType.java`: `BELIEF_CREATED`, `BELIEF_REINFORCED`, `BELIEF_SUPERSEDED`, `CONTRADICTION_RECORDED`, `CANDIDATE_REJECTED`, `CONFLICT_RESOLVED`.
- `BeliefStatus.java`: `ACTIVE`, `ARCHIVED`, `CONFLICTING`, `REJECTED`.
- `BeliefType.java`: `FACT`, `OPINION`, `UNCERTAIN`, `INTENTION`, `HYPOTHETICAL`.
- `ConflictStatus.java`: `OPEN`, `RESOLVED`.
- `EvidencePolarity.java`: `SUPPORTS`, `CONTRADICTS`.
- `RevisionAction.java`: `CREATE_NEW`, `REINFORCE_EXISTING`, `SUPERSEDE_EXISTING`, `RECORD_CONTRADICTION`, `REJECT_CANDIDATE`, `RESOLVE_CONFLICT`.
- `RevisionStrategyType.java`: `RECENCY`, `CONFIDENCE`, `WEIGHTED`, `MANUAL`.

### `AuditableEntity.java`

Purpose: base class for entities with timestamps.

Fields:

- `createdAt`, `updatedAt`.

Lifecycle methods:

- `prePersist()`: sets both timestamps before insert.
- `preUpdate()`: updates `updatedAt` before update.

Public methods:

- `getCreatedAt()`: returns creation timestamp.
- `getUpdatedAt()`: returns last update timestamp.

### `Belief.java`

Purpose: central domain entity representing a temporal, explainable belief.

Important fields:

- identity: `id`
- subject/object: `entityId`, `entityType`, `relation`, `value`, `normalizedValue`
- epistemic state: `confidence`, `status`, `beliefType`
- provenance: `evidenceSummary`, `conversationId`, `sourceStatement`
- revision lineage: `revisionCount`, `parentBelief`, `parentBeliefId`
- temporal validity: `validFrom`, `validTo`
- concurrency: `version`

Constructors:

- protected no-args constructor: required by JPA.
- private builder constructor: validates and initializes a belief from `Builder`.

Domain methods:

- `builder()`: creates a fluent builder.
- `sameBeliefValue(String candidateValue)`: compares normalized values.
- `isActive()`: true when status is `ACTIVE`.
- `reinforce(double incomingConfidence, String summary)`: updates confidence using weighted reinforcement and increments revision count.
- `archive(Instant archivedAt)`: marks belief archived and sets `validTo`.
- `markConflicting()`: marks belief as conflicting.
- `activate()`: marks belief active and clears `validTo`.
- `reject()`: marks belief rejected.
- `inheritRevisionFrom(Belief parent)`: attaches parent and increments revision lineage.
- `normalize(String value)`: lowercases, removes punctuation-like characters, and produces comparison key.
- `clampConfidence(double value)`: keeps confidence between 0 and 1 and handles `NaN`.

Internal helper:

- `requireText(String value, String field)`: validates required text fields.

Getter methods:

- `getId`, `getEntityId`, `getEntityType`, `getRelation`, `getValue`, `getNormalizedValue`, `getConfidence`, `getStatus`, `getBeliefType`, `getEvidenceSummary`, `getConversationId`, `getSourceStatement`, `getRevisionCount`, `getParentBelief`, `getParentBeliefId`, `getValidFrom`, `getValidTo`, `getVersion`.

Nested `Builder` methods:

- `id`, `entityId`, `entityType`, `relation`, `value`, `confidence`, `status`, `beliefType`, `evidenceSummary`, `conversationId`, `sourceStatement`, `revisionCount`, `parentBelief`, `validFrom`, `validTo`: set corresponding fields.
- `build()`: creates the immutable-ish `Belief` entity instance.

### `BeliefAuditEvent.java`

Purpose: operational audit event for important write-path actions.

Constructors:

- protected no-args constructor: required by JPA.
- public constructor: creates UUID, links belief, sets event type, actor, summary, metadata.

Methods:

- `getId`, `getBelief`, `getBeliefId`, `getEventType`, `getActor`, `getSummary`, `getMetadataJson`: return fields.

### `BeliefConflict.java`

Purpose: explicit contradiction between two beliefs.

Constructors:

- protected no-args constructor: required by JPA.
- public constructor: creates conflict between belief A and belief B, with status/reason.

Methods:

- `resolve(String resolutionReason)`: marks conflict resolved, sets `resolvedAt`, appends resolution reason.
- `getId`, `getBeliefA`, `getBeliefAId`, `getBeliefB`, `getBeliefBId`, `getStatus`, `getReason`, `getResolvedAt`: return fields.

### `BeliefEvidence.java`

Purpose: evidence statement supporting or contradicting a belief.

Constructors:

- protected no-args constructor: required by JPA.
- public constructor: creates UUID and stores belief, conversation, statement, polarity, confidence impact, observed timestamp.

Methods:

- `getId`, `getBelief`, `getConversationId`, `getStatement`, `getPolarity`, `getConfidenceImpact`, `getObservedAt`: return fields.

### `BeliefRevision.java`

Purpose: algorithmic decision record for belief changes.

Constructors:

- protected no-args constructor: required by JPA.
- public constructor: creates UUID and stores current belief, previous belief, action, strategy, confidence transition, and reason.

Methods:

- `getId`, `getBelief`, `getBeliefId`, `getPreviousBelief`, `getPreviousBeliefId`, `getAction`, `getStrategy`, `getPreviousConfidence`, `getNewConfidence`, `getReason`: return fields.

## Parser Layer

### `BeliefParser.java`

Purpose: parser interface.

Methods:

- `parse(ParseBeliefCommand command)`: converts raw statement command into structured `ParsedBelief`.

### `ParseBeliefCommand.java`

Purpose: parser input record.

Fields:

- `statement`, `entityId`, `entityType`, `conversationId`.

### `ParsedBelief.java`

Purpose: parser output record.

Fields:

- `entityId`, `entityType`, `relation`, `value`, `confidence`, `beliefType`, `evidenceSummary`, `conversationId`, `sourceStatement`, `observedAt`, `cues`.

Methods:

- `hasCue(String cue)`: true when parser detected a named cue such as `correction` or `hypothetical`.

### `HeuristicBeliefParser.java`

Purpose: deterministic parser implementation.

Patterns:

- `MOVE_PATTERN`: detects movement/location.
- `LIVE_PATTERN`: detects current residence.
- `LEARN_PATTERN`: detects learning topics.
- `PREFER_PATTERN`: detects preferences.
- `FAVORITE_PATTERN`: detects favorite statements.
- `DISLIKE_PATTERN`: detects dislikes.
- `WORK_PATTERN`: detects workplace.

Methods:

- `parse(ParseBeliefCommand command)`: validates statement, extracts cues, classifies belief type, extracts relation/value, scores confidence, returns `ParsedBelief`.
- `normalizeStatement(String statement)`: trims and validates non-blank statement.
- `classify(String lower, Set<String> cues)`: chooses `BeliefType`.
- `extractCues(String lower)`: detects correction, hypothetical, uncertain, intention, and certainty cues.
- `containsAny(String text, String... needles)`: helper for cue detection.
- `extractRelationValue(String statement, String lower)`: maps sentence pattern to relation/value pair.
- `matches(Pattern pattern, String statement)`: returns first capture group if pattern matches.
- `fallbackExtraction(String statement)`: creates generic `stated_attribute` when no known pattern matches.
- `cleanValue(String value)`: removes filler words and punctuation from extracted value.
- `scoreConfidence(String lower, BeliefType type, Set<String> cues, Extraction extraction)`: assigns heuristic confidence.
- nested `Extraction` record: holds internal `relation` and `value`.

## Query Layer

### `BeliefSearchCriteria.java`

Purpose: immutable search filter input.

Fields:

- `entityId`, `relation`, `status`, `beliefType`, `minConfidence`, `createdAfter`, `createdBefore`.

### `BeliefSpecifications.java`

Purpose: dynamic JPA filtering logic.

Methods:

- `matching(BeliefSearchCriteria criteria)`: builds a Spring Data `Specification<Belief>` by composing only filters that are present.

## Repository Layer

Spring Data generates implementation classes at runtime from these interfaces.

### `BeliefRepository.java`

Purpose: persistence queries for `Belief`.

Methods:

- `findByEntityIdAndRelationAndStatus(...)`: finds beliefs matching entity, relation, and status.
- `findByEntityIdAndRelationInAndStatus(...)`: finds active related beliefs across multiple relation names.
- `findByEntityIdOrderByUpdatedAtDesc(...)`: returns all beliefs for an entity newest-first.
- `findByParentBelief_IdOrderByCreatedAtAsc(...)`: returns child beliefs for a revision chain.
- `countByStatus(...)`: counts beliefs by status.
- `countByEntityIdAndStatus(...)`: counts beliefs for one entity/status.
- `averageConfidence()`: JPQL query returning average confidence.
- `findEntityMemoryAsOf(...)`: JPQL temporal query returning beliefs valid at a timestamp.

### `BeliefEvidenceRepository.java`

Purpose: persistence queries for evidence.

Methods:

- `findByBelief_IdOrderByObservedAtAsc(UUID beliefId)`: returns evidence timeline for one belief.

### `BeliefRevisionRepository.java`

Purpose: persistence queries for revision records.

Methods:

- `findByBelief_IdOrderByCreatedAtAsc(UUID beliefId)`: returns revisions for one belief.
- `findByPreviousBelief_IdOrderByCreatedAtAsc(UUID previousBeliefId)`: returns revisions that reference a previous belief.

### `BeliefConflictRepository.java`

Purpose: persistence queries for conflicts.

Methods:

- `findByStatusOrderByCreatedAtDesc(ConflictStatus status)`: returns open/resolved conflicts newest-first.
- `findByBeliefA_IdOrBeliefB_IdOrderByCreatedAtDesc(UUID beliefAId, UUID beliefBId)`: returns conflicts involving one belief.
- `countByStatus(ConflictStatus status)`: counts conflicts by status.

### `BeliefAuditEventRepository.java`

Purpose: persistence queries for audit events.

Methods:

- `findByBelief_IdOrderByCreatedAtAsc(UUID beliefId)`: returns audit timeline for one belief.

## Revision Layer

### `RevisionStrategy.java`

Purpose: strategy interface for belief revision algorithms.

Methods:

- `type()`: returns strategy enum.
- `decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context)`: decides what action to take for a contradiction.

### `RevisionContext.java`

Purpose: runtime context for revision decisions.

Fields:

- `observedAt`.

Methods:

- `now()`: creates context with current timestamp.

### `RevisionDecision.java`

Purpose: immutable algorithm decision.

Fields:

- `action`, `reason`, `candidateScore`, `existingScore`.

Methods:

- `of(...)`: factory method for creating decisions.

### `RevisionResult.java`

Purpose: output from `BeliefRevisionEngine`.

Fields:

- `belief`, `action`, `strategy`, `message`.

### `RecencyRevisionStrategy.java`

Purpose: strategy that favors recent correction evidence.

Methods:

- `type()`: returns `RECENCY`.
- `decide(...)`: supersedes when correction cue exists or candidate confidence is high; otherwise records contradiction.

### `ConfidenceRevisionStrategy.java`

Purpose: strategy that compares confidence scores.

Fields:

- `REPLACEMENT_MARGIN`: minimum confidence advantage required to replace active belief.

Methods:

- `type()`: returns `CONFIDENCE`.
- `decide(...)`: supersedes stronger candidate, rejects much weaker candidate, records contradiction for close scores.

### `WeightedRevisionStrategy.java`

Purpose: default strategy combining confidence, belief age decay, and correction cues.

Methods:

- `type()`: returns `WEIGHTED`.
- `decide(...)`: computes candidate/existing scores and chooses supersede, contradiction, or rejection.
- `recencyDecay(Instant validFrom, Instant observedAt)`: lowers weight of older beliefs while preserving a minimum score.

### `RevisionStrategyFactory.java`

Purpose: runtime resolver for revision strategies.

Methods:

- constructor: indexes injected strategies by `RevisionStrategyType`.
- `get(RevisionStrategyType type)`: returns selected strategy, defaults to `WEIGHTED`, rejects `MANUAL` for ingestion.

### `RelationSemantics.java`

Purpose: relation-level contradiction rules.

Fields:

- `EXCLUSIVE_RELATIONS`: relations where one active value usually replaces another, such as `lives_in`.

Methods:

- private constructor: prevents instantiation.
- `relatedRelations(String relation)`: returns relation set to check for contradictions.
- `isContradiction(Belief existing, ParsedBelief candidate)`: determines whether candidate contradicts existing belief.

## Security Layer

### `SecurityConfig.java`

Purpose: Spring Security configuration.

Methods:

- `securityFilterChain(HttpSecurity http, BeliefDbSecurityProperties properties, JwtAuthenticationFilter jwtAuthenticationFilter)`: disables CSRF, uses stateless sessions, configures public/authenticated endpoints, and installs JWT filter.

### `JwtService.java`

Purpose: HMAC JWT creation and validation for local/API authentication.

Fields:

- `HMAC_ALGORITHM`: uses `HmacSHA256`.

Methods:

- `createToken(String subject, Duration ttl)`: creates signed JWT with issuer, subject, issued-at, and expiration.
- `validateAndExtractSubject(String token)`: validates signature, issuer, expiration, and returns subject.
- `sign(String unsigned)`: signs header.payload with shared secret.
- `base64Url(byte[] bytes)`: URL-safe Base64 without padding.
- `constantTimeEquals(String left, String right)`: timing-safe signature comparison.

### `JwtAuthenticationFilter.java`

Purpose: request filter that authenticates bearer tokens.

Methods:

- `doFilterInternal(...)`: if security enabled, reads `Authorization: Bearer ...`, validates JWT, and sets Spring Security authentication.

## Service Layer

### `BeliefIngestionService.java`

Purpose: high-level ingestion orchestration.

Methods:

- `ingest(ParseBeliefCommand command, RevisionStrategyType strategyType)`: parses raw command and delegates to revision engine.

### `BeliefRevisionEngine.java`

Purpose: core transactional algorithm for evolving beliefs.

Methods:

- `revise(ParsedBelief parsedBelief, RevisionStrategyType strategyType)`: main write path. Loads active related beliefs, reinforces same beliefs, creates new beliefs, or delegates contradiction handling to a strategy.
- `applyDecision(...)`: routes strategy decision to the correct mutation method.
- `supersedeExisting(...)`: archives old belief, creates active replacement, writes evidence/conflict/revision/audit.
- `recordContradiction(...)`: creates conflicting belief, writes open conflict, evidence, revision, and audit event.
- `rejectCandidate(...)`: stores rejected candidate for history, writes contradicting evidence/revision/audit.
- `newBelief(...)`: creates a `Belief` from parsed candidate and chosen status.
- `supportingEvidence(...)`: creates `BeliefEvidence` with `SUPPORTS`.
- `metadata(ParsedBelief parsedBelief)`: creates small JSON metadata string for audit events.
- `escape(String value)`: escapes JSON-sensitive characters in metadata strings.

### `BeliefQueryService.java`

Purpose: read-side belief queries.

Methods:

- `search(BeliefSearchCriteria criteria, Pageable pageable)`: paginated dynamic search.
- `get(UUID id)`: fetches one belief or throws `BeliefNotFoundException`.
- `byEntity(String entityId)`: returns all beliefs for an entity.
- `byEntityAsOf(String entityId, Instant asOf)`: returns temporal memory valid at a timestamp.
- `history(UUID beliefId)`: walks parent/child revision chain with cycle protection.
- `conflicts(ConflictStatus status)`: returns open/resolved conflicts, defaulting to open.
- `appendHistory(Belief belief, List<Belief> history, Set<UUID> visited)`: recursive helper for revision tree traversal.

### `ExplainabilityService.java`

Purpose: builds complete explanation response.

Methods:

- `explain(UUID beliefId)`: loads belief, evidence, revisions, conflicts, and delegates response assembly to `ExplanationResponse.from`.

### `ConflictResolutionService.java`

Purpose: manual conflict resolution.

Methods:

- `resolve(UUID conflictId, UUID winningBeliefId, String reason)`: loads conflict, selects winner, archives loser, resolves conflict, writes revision/audit event.
- `selectWinner(UUID winningBeliefId, Belief beliefA, Belief beliefB)`: chooses explicit winner or higher-confidence side.

Nested records:

- `ConflictResolutionResult`: contains resolved conflict, winning belief, and archived belief.

### `BeliefStatsService.java`

Purpose: aggregate memory-store metrics.

Methods:

- `stats()`: counts beliefs by status, counts open conflicts, and returns average confidence.

### `AuditLogService.java`

Purpose: audit event write/read service.

Methods:

- `record(Belief belief, AuditEventType eventType, String summary, String metadataJson)`: saves audit event.
- `forBelief(UUID beliefId)`: returns audit event timeline for one belief.

### Exceptions

#### `BeliefNotFoundException.java`

Purpose: thrown when belief UUID is missing.

Methods:

- constructor `BeliefNotFoundException(UUID id)`: builds message.

#### `ConflictNotFoundException.java`

Purpose: thrown when conflict UUID is missing.

Methods:

- constructor `ConflictNotFoundException(UUID id)`: builds message.

## Resource Files

### `src/main/resources/application.yml`

Purpose: runtime configuration.

Sections:

- `spring.application`: app name.
- `spring.datasource`: PostgreSQL connection from environment variables.
- `spring.flyway`: migration settings.
- `spring.jpa`: validates schema and disables Open Session in View.
- `server`: port.
- `beliefdb.security`: auth flags and JWT settings.
- `management`: health/info endpoint exposure.
- `logging`: logging levels.

### `src/main/resources/db/migration/V1__initial_beliefdb_schema.sql`

Purpose: initial database schema.

Creates tables:

- `beliefs`
- `belief_evidence`
- `belief_revisions`
- `belief_conflicts`
- `belief_audit_events`

Creates constraints:

- primary keys
- foreign keys
- enum-like check constraints
- confidence bounds
- temporal validity checks
- no self-conflict check

Creates indexes:

- active belief lookup
- entity memory query
- confidence filtering
- temporal query
- conversation lookup
- evidence/revision/conflict/audit timelines

## Test Files

### `BeliefControllerTest.java`

Purpose: MockMvc controller test.

Methods:

- `ingestsBeliefStatement()`: verifies `POST /api/v1/beliefs/ingest` returns expected action and belief fields.

Nested records:

- `Request`: small test request payload.

### `HeuristicBeliefParserTest.java`

Purpose: parser unit tests.

Methods:

- `parsesHypotheticalMoveAsTemporalLocationBelief()`: verifies hypothetical move extraction.
- `parsesCorrectionCueAndFavoritePreference()`: verifies correction cue and favorite/preference extraction.
- `fallsBackToStatedAttributeWhenNoKnownPatternMatches()`: verifies fallback relation behavior.

### `BeliefRepositoryIntegrationTest.java`

Purpose: Testcontainers repository test for PostgreSQL/JPA behavior.

Methods:

- `postgresProperties(DynamicPropertyRegistry registry)`: wires Testcontainers datasource into Spring test context.
- `findsActiveBeliefsByEntityAndRelatedRelation()`: verifies active relation lookup.

Note: this test only runs when `RUN_TESTCONTAINERS=true`.

### `RelationSemanticsTest.java`

Purpose: contradiction rule test.

Methods:

- `detectsExclusiveRelationContradiction()`: verifies `lives_in` value changes are contradictions.

### `RevisionStrategyTest.java`

Purpose: revision algorithm tests.

Methods:

- `recencyStrategySupersedesWhenIncomingBeliefHasCorrectionCue()`: verifies correction cue supersedes old belief.
- `confidenceStrategyRejectsMuchWeakerContradictions()`: verifies weak candidate rejection.
- `weightedStrategyUsesCorrectionCueToOvercomeOldBelief()`: verifies weighted strategy uses correction and age decay.
- `activePreference(...)`: helper to create existing belief.
- `parsedPreference(...)`: helper to create candidate parsed belief.

### `ConflictResolutionServiceTest.java`

Purpose: manual conflict resolution unit tests.

Methods:

- `resolvesConflictByActivatingWinnerAndArchivingLoser()`: verifies winner active, loser archived, conflict resolved, revision written.
- `rejectsWinnerOutsideConflictPair()`: verifies invalid winner UUID is rejected.
- `belief(...)`: helper to create belief fixture.

## Scripts

### `scripts/demo-beliefdb.sh`

Purpose: demo script for interviews.

Steps:

- sets default `BASE_URL` and `ENTITY_ID`
- ingests initial preference
- ingests correction
- ingests hypothetical future intent
- queries entity memory
- queries open conflicts
- queries stats

### `scripts/smoke-test.sh`

Purpose: quick runtime sanity test.

Steps:

- calls `/actuator/health`
- ingests `I live in Hyderabad.`
- checks response contains an action
- queries entity memory and checks the entity exists

## Documentation Files

### `README.md`

Purpose: main GitHub landing page with project pitch, quick start, REST API, build commands, and links.

### `docs/ARCHITECTURE.md`

Purpose: architecture diagrams, ER diagram, UML/class diagram, sequence diagrams, design patterns, algorithms, testing strategy, Docker, CI, roadmap, and interview talking points.

### `docs/API_EXAMPLES.md`

Purpose: copy-paste `curl` examples for all main endpoints.

### `docs/DATABASE_DESIGN.md`

Purpose: detailed schema/table/index/scaling explanation.

### `docs/HANDOFF.md`

Purpose: short next-session guide with current state, first commands, known limitations, and demo narrative.

### `docs/INTERVIEW_GUIDE.md`

Purpose: interview pitch, system-design talking points, likely questions, and strong answers.

### `docs/NEXT_STEPS.md`

Purpose: explicit future checklist, command order, roadmap, demo story, and resume bullets.

### `docs/RESEARCH_PLAN.md`

Purpose: research questions, metrics, dataset ideas, and strategy evaluation plan.

### `docs/SCALABILITY.md`

Purpose: scaling strategy by stage, bottleneck analysis, consistency model, and partitioning plan.

### `docs/TESTING_STRATEGY.md`

Purpose: test pyramid, coverage targets, and missing test checklist.

### `docs/adr/0001-belief-revision-strategies.md`

Purpose: explains why revision algorithms use Strategy pattern.

### `docs/adr/0002-relational-belief-store.md`

Purpose: explains why PostgreSQL is the first source-of-truth store.

### `docs/adr/0003-audit-events.md`

Purpose: explains why audit events are separate from revision records.

## What To Change Carefully

These files are central and should be modified carefully:

- `BeliefRevisionEngine.java`: core write-path algorithm.
- `Belief.java`: central domain model.
- `V1__initial_beliefdb_schema.sql`: schema must match JPA mappings.
- `RelationSemantics.java`: contradiction semantics.
- `BeliefController.java`: public API surface.
- `BeliefRepository.java`: query performance and derived query correctness.

## Common Extension Points

### Add A New Revision Strategy

1. Add enum value to `RevisionStrategyType`.
2. Implement `RevisionStrategy`.
3. Annotate implementation with `@Component`.
4. Add tests.
5. Update docs.

### Add A New Parser

1. Implement `BeliefParser`.
2. Choose implementation with Spring configuration/profile.
3. Keep output as `ParsedBelief`.
4. Do not change `BeliefRevisionEngine`.

### Add A New Belief Relation

1. Update parser extraction.
2. Update `RelationSemantics` if relation is exclusive or contradictory.
3. Add parser and contradiction tests.

### Add A New API Endpoint

1. Add request/response DTO if needed.
2. Add service method.
3. Add controller method.
4. Add MockMvc test.
5. Add API example.

## Known Verification Gap

The code has not yet been fully compiled in this environment because Gradle could not download the wrapper distribution from `services.gradle.org`.

Before relying on the project:

```bash
GRADLE_USER_HOME=.gradle-user-home ./gradlew clean test --no-daemon
docker compose up --build
scripts/demo-beliefdb.sh
```
