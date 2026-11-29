# Research Plan

BeliefDB has a research component: which belief revision policies produce useful, stable, explainable memory?

## Research Questions

1. Do recency-based strategies overreact to new evidence?
2. Do confidence-based strategies preserve stale beliefs too long?
3. Does weighted age decay improve correction handling?
4. When should contradictions remain unresolved?
5. How should parser uncertainty affect memory retrieval?

## Candidate Metrics

- Correction precision: how often a correction supersedes the intended old belief.
- Contradiction recall: how often true contradictions are detected.
- False overwrite rate: how often unrelated beliefs are archived incorrectly.
- Explanation completeness: percentage of beliefs with evidence and revision trail.
- Calibration error: gap between confidence and observed correctness.
- Query latency: active memory and explainability endpoint latency.

## Evaluation Dataset

Create synthetic conversation timelines:

```text
I live in Hyderabad.
I moved to Bangalore.
I may move to Germany next year.
Actually I am staying in Bangalore for now.
```

Label expected outcomes:

- create
- reinforce
- supersede
- conflict
- reject

Then add real anonymized conversation snippets if available.

## Experiment Design

Run the same timeline through multiple strategies:

- Recency
- Confidence
- Weighted
- Bayesian future strategy
- AGM future strategy

Compare decisions, confidence evolution, and conflict counts.

## Future Research Extensions

- Bayesian confidence update.
- AGM belief revision.
- Confidence calibration.
- LLM parser uncertainty propagation.
- Active learning for user-confirmed conflict resolution.
