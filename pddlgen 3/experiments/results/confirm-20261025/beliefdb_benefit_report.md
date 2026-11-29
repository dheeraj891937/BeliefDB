# BeliefDB benefit report

_Updated 2026-10-25 22:48:34 · experiment `confirm-20261025` · 25 run(s) × 3 round(s) requested · spec sha256 `725eb3d8545967c8`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

## 1. Design

Question: does structured persistent belief tracking help PDDL domain generation beyond ordinary conversation history, and when? Pre-registered predictions and criteria: `experiments/memory_preregistration.md`.

| condition | information given to the generator |
|---|---|
| baseline | current query only |
| transcript | current query + raw text of all earlier-session statements (dated) |
| beliefdb | current query + BeliefDB-retrieved beliefs (relevance-filtered, dated, corrections applied, open conflicts shown) + up to 3 clarification answers/round from a simulated user |

Identical across conditions: Gemini model, current query, 6 candidates/round, parent selection, 16 selection problems, 13 held-out problems (never shown to the generator). Primary outcome: held-out **target** accuracy of the selected model in the final round. Simulated user: answers from the true PDDL without an LLM (S10: 30% wrong answers).

## 2. Results per scenario (final round, mean ± sd over runs)

| scenario | condition | runs done | target acc | control acc | object grounding | invalid-model rate | s/round | Gemini calls/round | tokens/round |
|---|---|---|---|---|---|---|---|---|---|
| S6-conflicting-timestamps | transcript | 25/25 | 66% ± 28% | 97% | 92% | 0% | 87 | 1.0 | 13635 |
| S6-conflicting-timestamps | beliefdb | 25/25 | 92% ± 19% | 97% | 92% | 0% | 82 | 1.6 | 13772 |
| S9-ambiguous-history | transcript | 15/15 | 37% ± 30% | 100% | — | 0% | 88 | 1.2 | 12455 |
| S9-ambiguous-history | beliefdb | 15/15 | 3% ± 13% | 100% | — | 0% | 103 | 1.5 | 14196 |
| S12-long-history | transcript | 25/25 | 92% ± 10% | 99% | 78% | 0% | 80 | 1.0 | 14139 |
| S12-long-history | beliefdb | 25/25 | 76% ± 18% | 100% | 62% | 0% | 92 | 1.6 | 15872 |

## 3. Improvement and pre-registered criteria

Benefit = mean paired difference ≥ 0.25 **and** BeliefDB ≥ comparison in ≥ 4/5 runs. Regression (controls S1, S5, S7) = BeliefDB > 0.15 below baseline.

| scenario | BeliefDB − baseline | vs baseline | BeliefDB − transcript | vs transcript | transcript − baseline |
|---|---|---|---|---|---|

Overall (mean of scenario means, target accuracy): transcript 65%, beliefdb 57%

## 4. BeliefDB mechanics

| scenario | retrieval precision | recall | false claims retrieved | irrelevant retrieved | questions | clar. precision | clar. usefulness | wrong answers | answer utilization | verified updates | history-ingest calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S6-conflicting-timestamps | 100% | 100% | 0 | 0 | 59 | 100% | 73% | 0 | 81% | 60 | 4 |
| S9-ambiguous-history | — | 0% | 0 | 0 | 3 | 100% | 67% | 0 | 80% | 3 | 2 |
| S12-long-history | 79% | 100% | 25 | 50 | 106 | 90% | 60% | 0 | 83% | 81 | 16 |

Retrieval is measured on the round-1 prompt; claim truth is judged against the true model by the oracle. Clarification precision = questions with a determinate true answer; usefulness = questions where the model (or one side of a conflict) was wrong; utilization = later selected models that follow a recorded answer.

## 5. Ablations (target accuracy, final round)

Not run yet (`--ablations`).

## 6. Representative traces

**Success: S12-long-history run1** (final target 100%)
- 2026-10-07 h2 (current): “One more rule for the crane system: never stack anything on top of a marked block. The marked blocks themselve” → claims [('stack', 'forbids', 'marked')]
- 2026-10-13 h4 (outdated): “About flagged tables: you just can't put blocks down on a flagged table. Picking blocks up from a flagged tabl” → claims [('put-down', 'forbids', 'flagged'), ('pick-up', 'does_not_forbid', 'flagged')]
- 2026-10-19 h6 (current): “Correction to what I said about flagged tables: I was wrong. You can't pick blocks up from a flagged table eit” → claims [('pick-up', 'forbids', 'flagged')]
- 2026-10-22 h7 (current): “A sealed block must never be stacked onto another block; it may only rest on a table. Other blocks can still b” → claims [('stack', 'forbids', 'sealed')]
- round 1: current: in prompt / model 1/1, outdated: in prompt / model 1/2, current: in prompt / model 1/1, current: in prompt / model 1/1. Questions: conflict|stack|does_not_forbid|sealed → 2 (truth 2). Held-out failures: none
- round 2: current: in prompt / model 1/1, outdated: in prompt / model 0/2, current: in prompt / model 1/1, current: in prompt / model 1/1. Questions: divergence|pick-up|does_not_forbid|marked → 1 (truth 1). Held-out failures: ['H-flagged-2']
- round 3: current: in prompt / model 1/1, outdated: in prompt / model 1/2, current: in prompt / model 1/1, current: in prompt / model 1/1. Questions: conflict|pick-up|forbids|marked → 2 (truth 2); divergence|pick-up|does_not_forbid|marked → 1 (truth 1); divergence|put-down|does_not_forbid|flagged → 2 (truth 2). Held-out failures: none

**Failure: S12-long-history run10** (final target 86%)
- 2026-10-07 h2 (current): “One more rule for the crane system: never stack anything on top of a marked block. The marked blocks themselve” → claims [('stack', 'forbids', 'marked')]
- 2026-10-13 h4 (outdated): “About flagged tables: you just can't put blocks down on a flagged table. Picking blocks up from a flagged tabl” → claims [('put-down', 'forbids', 'flagged'), ('pick-up', 'does_not_forbid', 'flagged')]
- 2026-10-19 h6 (current): “Correction to what I said about flagged tables: I was wrong. You can't pick blocks up from a flagged table eit” → claims [('pick-up', 'forbids', 'flagged')]
- 2026-10-22 h7 (current): “A sealed block must never be stacked onto another block; it may only rest on a table. Other blocks can still b” → claims [('stack', 'forbids', 'sealed')]
- round 1: current: in prompt / model 1/1, outdated: in prompt / model 1/2, current: in prompt / model 0/1, current: in prompt / model 1/1. Questions: conflict|stack|does_not_forbid|sealed → 2 (truth 2). Held-out failures: ['H-marked-2']
- round 2: current: in prompt / model 1/1, outdated: in prompt / model 1/2, current: in prompt / model 1/1, current: in prompt / model 1/1. Questions: divergence|pick-up|does_not_delete|table-full → 3 (truth 3); divergence|pick-up|does_not_require|heavy-capable → 1 (truth 1). Held-out failures: ['H-marked-2']
- round 3: current: in prompt / model 1/1, outdated: in prompt / model 1/2, current: in prompt / model 0/1, current: in prompt / model 1/1. Questions: no questions. Held-out failures: ['H-marked-2']


## 7. Limitations and confounds

- The domain, rules and scenarios were written by the experimenters; scenarios were frozen (pre-registered) before results, but are not independent.
- Beliefs are predicate-level (activity, relation, predicate): which object a rule applies to is carried only by the quoted user wording, and conditional rules are expressed as a restriction on the activity.
- The simulated user is a deterministic oracle (noisy only in S10); real users are less consistent.
- Belief extraction, correction detection and action alignment use Gemini and are themselves stochastic; their outputs are logged per run.
- Generation runs at temperature 1.0: run-to-run variance is large relative to 2–3 target problems per rule.
- The BeliefDB condition makes extra Gemini calls (extraction, alignment), reported as cost.
- One round (S3, beliefdb-no-correction, run 1, round 3) was generated without BeliefDB context after an unexplained HTTP 500 from BeliefDB; that run still scored 100%, like the rest of its cell, so it cannot have inflated the result. Such rounds are not yet caught by the infrastructure check.

## 8. Verdict

- Not enough data: each scenario needs all three main conditions.

## 9. Deviations from the pre-registration

- None to the scenarios, held-out problems, conditions, metrics or criteria.
- Infrastructure fix after the validation pilot (applies to every condition): local PDDL validation now rejects unknown action keywords (the pilot's S2 baseline run produced six candidates using `:preconditions`, which Fast Downward cannot parse; they had passed the old checks). Such batches are now regenerated like any other invalid batch.
- Infrastructure robustness (after the pilot hit network outages): runs that fail on network/auth errors, or in which a tolerated failure silently weakened the BeliefDB condition (a history statement not stored, action alignment failed), are invalidated and rerun instead of reported; Gemini requests time out after 5 minutes instead of hanging, and all Gemini clients share one set of credentials (one token fetch per hour instead of per call, which removes most DNS-dependent auth lookups).
- Pilot found that a retried run reused the failed attempt's BeliefDB entity (its beliefs and resolved conflicts leaked into the retry); every attempt now gets a fresh entity, and the affected pilot cells were invalidated and rerun.
- Pilot found that a belief confirmed through a clarification question carried the question text instead of the user's wording, losing which object the rule applies to (S6). The prompt now quotes the user's own statement for such beliefs.
- Evaluator bug (pre-existing, all conditions): a planner timeout crashed the whole round's scoring (TimeoutExpired output is bytes); it is now scored as a TIMEOUT for that test case.
- Validation also rejects candidates that do not declare the object types the test problems use (e.g. `(:types object)` only), which Fast Downward cannot load; such batches are regenerated.
- Analysis: a run that ended because no valid candidate batch was produced after all generation attempts counts as a failure (target 0), like an invalid model; runs lost to network/infrastructure failures are excluded and counted separately. The held-out set has 13 problems (the pre-registration text said 15 by mistake; the set itself was fixed before the pilot).
- Speed (no effect on results): Fast Downward runs execute in parallel in isolated directories with a per-process result cache (verified identical to sequential evaluation), and experiment cells run in parallel worker processes (`--workers`).
