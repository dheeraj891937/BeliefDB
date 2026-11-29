# BeliefDB Interview Guide

## One-Minute Pitch

BeliefDB is a backend memory system for conversational AI that stores evolving beliefs instead of static facts. Unlike a vector store or conversation summary, it models confidence, contradiction, temporal validity, evidence, revision history, and explainability. The central engineering problem is belief revision: when a user says something new, the system decides whether to reinforce, supersede, reject, or preserve a contradiction.

## Why This Is Not CRUD

CRUD apps store the latest state. BeliefDB stores the evolution of knowledge.

Example:

```text
I like Java.
Actually Rust is my favorite.
```

BeliefDB should not simply overwrite Java with Rust. It should archive the Java belief, create an active Rust belief, record the evidence, and explain why the change happened.

## System Design Talking Points

- Transaction boundary: belief, evidence, revision, and conflict records are written atomically.
- Query model: entity memory, temporal as-of memory, conflicts, explanations.
- Extensibility: revision algorithms are pluggable strategies.
- Explainability: every belief has supporting evidence and revision decisions.
- Scalability: active belief lookup is indexed by entity, relation, and status.
- Future scale: partition by tenant/entity, add event sourcing, async projections, and read replicas.

## Deep-Dive Topics

### Belief Revision

Explain why BeliefDB separates candidate extraction from revision policy.

### Data Modeling

Explain why evidence, revisions, and conflicts are separate normalized tables.

### Temporal Semantics

Explain the difference between:

- current active belief
- archived historical belief
- rejected candidate
- unresolved contradiction
- as-of memory

### Testing

Discuss:

- parser unit tests
- strategy unit tests
- service tests with mocks
- repository tests with Testcontainers
- API tests with MockMvc
- migration verification in CI

## Questions Interviewers May Ask

### How would you scale this?

Partition by tenant and entity. Keep active beliefs in a hot indexed table or projection. Move old evidence to cheaper storage. Use async projections for dashboard views. Add read replicas for explanation-heavy workloads.

### Why PostgreSQL instead of Neo4j?

The first version needs transactional consistency, constraints, auditability, and a relational revision trail. A graph projection can be added later for exploration, but the source of truth benefits from relational integrity.

### How do you calibrate confidence?

Start with deterministic parser confidence. Then collect labeled correction outcomes, fit calibration curves, and evaluate Brier score or expected calibration error. Add strategy A/B tests.

### How would an LLM integrate?

Keep `BeliefParser` as an interface. Add an LLM parser adapter that returns `ParsedBelief`. The revision engine should not care whether extraction was heuristic, model-based, or human-supplied.

### How do you prevent stale beliefs from polluting answers?

Query active beliefs first. Use temporal validity and confidence thresholds. Penalize older beliefs through strategy-level decay. Preserve old beliefs for explanation, not default retrieval.
