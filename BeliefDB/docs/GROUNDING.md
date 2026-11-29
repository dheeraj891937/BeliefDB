# Grounding Engine

The grounding engine turns BeliefDB from a single-perspective memory store into a
divergence-aware belief ledger for human–AI collaboration.

## Problem

In sustained collaboration three belief spaces evolve independently: what the agent
believes about the world, what the agent believes the human believes, and what has
actually been established as common ground. Agents that collapse these into one
context window miss user misconceptions, repeat what the human already knows, fail
to ask when they should, and interrupt when they should not.

The engine maintains the first two spaces as first-class persistent state (common
ground is derived), detects divergences between them, and decides when and how to
repair each gap by weighing the expected cost of leaving it unrepaired against the
interaction cost of interrupting the human.

## Model

- Every belief row carries a `perspective`: `AGENT_WORLD` or `HUMAN_MODEL`.
  Revision (reinforce / supersede / conflict / reject) runs independently per perspective.
- A belief pair is *grounded* when the human-model row matches the agent row and
  carries a `grounded_at` timestamp.
- `belief_divergences` stores detected gaps:
  - `CONTRADICTORY` — the two perspectives hold contradicting values.
  - `STALE_GROUNDING` — the pair was grounded once, but the agent's belief moved afterwards.
  - `UNGROUNDED` — the agent holds an exclusive-relation belief never established with the human.
- `grounding_acts` stores every decision with its full economic trace
  (expected benefit, interruption cost, net utility, budget before/after), so both
  interruptions and silences are explainable.

## Algorithm (CostAwareGroundingPolicy)

```text
expectedCostOfSilence (ECS) = P(gap is real) * severity * taskRelevance

P(gap real):  CONTRADICTORY   agentConf * humanConf
              STALE_GROUNDING agentConf * max(0.5, humanConf)
              UNGROUNDED      agentConf * 0.6
severity:     FACT 1.0 > INTENTION 0.8 > OPINION 0.6 > UNCERTAIN 0.45 > HYPOTHETICAL 0.3
              (+15% for exclusive relations)
relevance:    2^(-ageHours / halfLife), floored at 0.15

benefit(TELL)    = ECS * agentConf              cost 0.12
benefit(ASK)     = ECS * (0.4 + 0.6*uncertainty) cost 0.30
benefit(CONFIRM) = ECS * (0.5 + 0.5*agentConf)   cost 0.18

act = argmax(benefit - cost); SILENT if nothing clears the threshold
```

An interruption budget (token bucket over a sliding window, default 1.0 per 30
minutes) caps how often the human may be interrupted. Only gaps with
`ECS >= criticalExpectedCost` (default 0.75) may override an exhausted budget.

The policy is behind the `GroundingPolicy` interface; a learned or research-derived
policy plugs in without touching detection, persistence, or the API.

## Loop and API

```text
POST /api/v1/grounding/scan/{entityId}        detect + persist divergences
GET  /api/v1/grounding/divergences?entityId=  list divergences
POST /api/v1/grounding/plan/{entityId}        run policy, record acts under budget
GET  /api/v1/grounding/acts?entityId=         list acts
POST /api/v1/grounding/acts/{id}/outcome      feed the human response back
GET  /api/v1/grounding/acts/{id}/explain      full decision trace
```

Outcomes close the loop through the normal revision engine:

- `HUMAN_CONFIRMED` mirrors the agent belief into the human model and stamps both grounded.
- `HUMAN_CORRECTED` ingests the human's statement into *both* perspectives (human is authoritative).
- `HUMAN_UNSURE` / `NO_RESPONSE` reopen the divergence.

Ingestion accepts an optional `perspective` field; human utterances about their own
beliefs should be ingested as `HUMAN_MODEL`, agent/environment observations as
`AGENT_WORLD` (the default).

## Evaluation

`GroundingReplayEvaluationTest` replays a hand-labeled collaboration timeline
through detector + policy and computes the headline metrics of the problem
statement: interruption precision, interruption recall, and redundancy count
(interruptions about already-grounded, agreeing pairs). The shipped policy scores
1.0 / 1.0 / 0 on the curated timeline; the harness is the baseline for comparing
future research policies.

## Research extension points

- `GroundingPolicy` — swap the deterministic cost rule for a learned/Bayesian policy.
- `DivergenceDetector` — richer belief identity (paraphrase matching, LLM extraction).
- Second-order updates — what delivering an act justifies believing about the human.
- Calibration — does confidence in "the human knows X" match observed outcomes.
- Multi-party common ground.
