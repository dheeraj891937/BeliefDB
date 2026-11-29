# ADR 0001: Use Strategy Pattern For Belief Revision

## Status

Accepted

## Context

BeliefDB needs to support multiple algorithms for deciding what to do with a new belief candidate:

- reinforce an existing belief
- supersede an existing belief
- record contradiction
- reject weak evidence

The correct algorithm is a research and product question. Hard-coding one policy into the service layer would make the system hard to test and hard to extend.

## Decision

Use `RevisionStrategy` as a Strategy interface.

Current strategies:

- `RecencyRevisionStrategy`
- `ConfidenceRevisionStrategy`
- `WeightedRevisionStrategy`

`RevisionStrategyFactory` chooses the implementation at runtime.

## Consequences

Benefits:

- Algorithms can be tested independently.
- Future Bayesian or AGM strategies can be added without rewriting ingestion.
- API clients can choose a strategy per ingestion request.

Tradeoffs:

- Strategy selection must be validated.
- Some concepts, such as manual resolution, are not algorithmic strategies and need explicit handling.
