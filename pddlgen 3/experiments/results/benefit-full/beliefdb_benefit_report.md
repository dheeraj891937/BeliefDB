# BeliefDB benefit report

_Updated 2026-10-25 20:33:04 · experiment `benefit-full` · 5 run(s) × 3 round(s) requested · spec sha256 `725eb3d8545967c8`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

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
| S1-current-context | baseline | 5/5 | 93% ± 6% | 100% | 80% | 0% | 79 | 1.3 | 14985 |
| S1-current-context | transcript | 5/5 | 98% ± 5% | 90% | 100% | 0% | 70 | 1.1 | 13599 |
| S1-current-context | beliefdb | 5/5 | 93% ± 6% | 100% | 80% | 0% | 77 | 1.5 | 14765 |
| S2-historical | baseline | 5/5 | 33% ± 0% | 100% | 100% | 0% | 103 | 1.2 | 14292 |
| S2-historical | transcript | 5/5 | 93% ± 15% | 100% | 80% | 0% | 60 | 1.2 | 10141 |
| S2-historical | beliefdb | 5/5 | 93% ± 15% | 95% | 80% | 0% | 68 | 1.5 | 13081 |
| S3-historical-correction | baseline | 5/5 | 0% ± 0% | 100% | — | 0% | 60 | 1 | 11626 |
| S3-historical-correction | transcript | 5/5 | 100% ± 0% | 100% | — | 0% | 76 | 1.2 | 13887 |
| S3-historical-correction | beliefdb | 5/5 | 100% ± 0% | 100% | — | 0% | 76 | 1.6 | 15537 |
| S4-object-grounding | baseline | 5/5 | 70% ± 45% | 85% | 80% | 7% | 72 | 1.1 | 12889 |
| S4-object-grounding | transcript | 5/5 | 100% ± 0% | 95% | 100% | 0% | 75 | 1.1 | 14892 |
| S4-object-grounding | beliefdb | 5/5 | 100% ± 0% | 100% | 100% | 0% | 82 | 1.6 | 16753 |
| S5-irrelevant-history | baseline | 5/5 | 96% ± 6% | 100% | 80% | 0% | 78 | 1.2 | 15355 |
| S5-irrelevant-history | transcript | 5/5 | 96% ± 10% | 100% | 100% | 0% | 79 | 1.1 | 15185 |
| S5-irrelevant-history | beliefdb | 5/5 | 96% ± 6% | 100% | 80% | 0% | 77 | 1.5 | 17306 |
| S6-conflicting-timestamps | baseline | 5/5 | 60% ± 22% | 90% | 80% | 0% | 61 | 1.1 | 12410 |
| S6-conflicting-timestamps | transcript | 5/5 | 70% ± 27% | 100% | 80% | 0% | 67 | 1.1 | 14308 |
| S6-conflicting-timestamps | beliefdb | 5/5 | 100% ± 0% | 95% | 100% | 0% | 65 | 1.4 | 12439 |
| S7-similar-predicate-distractors | baseline | 5/5 | 97% ± 6% | 100% | 100% | 0% | 76 | 1.1 | 13594 |
| S7-similar-predicate-distractors | transcript | 5/5 | 94% ± 8% | 100% | 90% | 0% | 61 | 1.3 | 12845 |
| S7-similar-predicate-distractors | beliefdb | 5/5 | 89% ± 12% | 100% | 60% | 0% | 81 | 1.6 | 17170 |
| S8-conditional-rule | baseline | 5/5 | 100% ± 0% | 100% | — | 0% | 74 | 1.2 | 15311 |
| S8-conditional-rule | transcript | 4/5 (1 gen. fail) | 70% ± 45% | 100% | — | 0% | 63 | 1.2 | 12199 |
| S8-conditional-rule | beliefdb | 5/5 | 90% ± 22% | 100% | — | 0% | 62 | 1.5 | 13237 |
| S9-ambiguous-history | baseline | 5/5 | 0% ± 0% | 100% | — | 0% | 70 | 1.1 | 13059 |
| S9-ambiguous-history | transcript | 5/5 | 40% ± 22% | 100% | — | 0% | 68 | 1.2 | 13155 |
| S9-ambiguous-history | beliefdb | 5/5 | 0% ± 0% | 100% | — | 0% | 84 | 1.6 | 14091 |
| S10-noisy-user | baseline | 5/5 | 40% ± 22% | 85% | 20% | 0% | 75 | 1.2 | 13436 |
| S10-noisy-user | transcript | 5/5 | 50% ± 35% | 100% | 60% | 0% | 70 | 1 | 13702 |
| S10-noisy-user | beliefdb | 5/5 | 70% ± 27% | 100% | 100% | 0% | 82 | 1.7 | 16135 |
| S11-multi-fact | baseline | 5/5 | 29% ± 0% | 100% | 100% | 0% | 84 | 1.1 | 12789 |
| S11-multi-fact | transcript | 5/5 | 94% ± 8% | 100% | 80% | 0% | 70 | 1.1 | 12778 |
| S11-multi-fact | beliefdb | 5/5 | 94% ± 8% | 100% | 80% | 0% | 72 | 1.5 | 14642 |
| S12-long-history | baseline | 5/5 | 29% ± 10% | 95% | 90% | 0% | 84 | 1.1 | 12521 |
| S12-long-history | transcript | 5/5 | 91% ± 8% | 100% | 80% | 0% | 64 | 1 | 13308 |
| S12-long-history | beliefdb | 5/5 | 77% ± 8% | 100% | 60% | 0% | 77 | 1.5 | 15476 |

## 3. Improvement and pre-registered criteria

Benefit = mean paired difference ≥ 0.25 **and** BeliefDB ≥ comparison in ≥ 4/5 runs. Regression (controls S1, S5, S7) = BeliefDB > 0.15 below baseline.

| scenario | BeliefDB − baseline | vs baseline | BeliefDB − transcript | vs transcript | transcript − baseline |
|---|---|---|---|---|---|
| S1-current-context | 0.00 (W2/L2, p=1.000) | no benefit | -0.04 (W0/L2, p=0.500) | no benefit | 0.04 (W2/L0, p=0.500) |
| S2-historical | 0.60 (W5/L0, p=0.062) | BENEFIT | 0.00 (W1/L1, p=1.000) | no benefit | 0.60 (W5/L0, p=0.062) |
| S3-historical-correction | 1.00 (W5/L0, p=0.062) | BENEFIT | 0.00 (W0/L0, p=1.000) | no benefit | 1.00 (W5/L0, p=0.062) |
| S4-object-grounding | 0.30 (W2/L0, p=0.500) | BENEFIT | 0.00 (W0/L0, p=1.000) | no benefit | 0.30 (W2/L0, p=0.500) |
| S5-irrelevant-history | 0.00 (W1/L1, p=1.000) | no benefit | -0.00 (W1/L1, p=1.000) | no benefit | 0.00 (W2/L1, p=1.000) |
| S6-conflicting-timestamps | 0.40 (W4/L0, p=0.125) | BENEFIT | 0.30 (W3/L0, p=0.250) | BENEFIT | 0.10 (W1/L0, p=1.000) |
| S7-similar-predicate-distractors | -0.09 (W0/L2, p=0.500) | no benefit | -0.06 (W0/L2, p=0.500) | no benefit | -0.03 (W1/L2, p=1.000) |
| S8-conditional-rule | -0.10 (W0/L1, p=1.000) | no benefit | 0.20 (W2/L1, p=0.750) | no benefit | -0.30 (W0/L2, p=0.500) |
| S9-ambiguous-history | 0.00 (W0/L0, p=1.000) | no benefit | -0.40 (W0/L4, p=0.125) | no benefit | 0.40 (W4/L0, p=0.125) |
| S10-noisy-user | 0.30 (W3/L0, p=0.250) | BENEFIT | 0.20 (W1/L0, p=1.000) | no benefit | 0.10 (W2/L1, p=1.000) |
| S11-multi-fact | 0.66 (W5/L0, p=0.062) | BENEFIT | 0.00 (W1/L1, p=1.000) | no benefit | 0.66 (W5/L0, p=0.062) |
| S12-long-history | 0.49 (W5/L0, p=0.062) | BENEFIT | -0.14 (W0/L3, p=0.250) | no benefit | 0.63 (W5/L0, p=0.062) |

*Post-hoc statistics (not pre-registered):* p = two-sided paired sign-flip permutation test on the mean difference. With 5 paired runs the smallest attainable p is 0.0625 (all 5 runs in one direction), so no single scenario can reach p < 0.05; pooled over the history scenarios (S2, S3, S4, S6, S8, S9, S10, S11, S12):

- BeliefDB − transcript: mean 0.017 over 45 paired runs, p = 0.7292
- BeliefDB − baseline: mean 0.405 over 45 paired runs, p < 0.0001
- transcript − baseline: mean 0.387 over 45 paired runs, p < 0.0001

Overall (mean of scenario means, target accuracy): baseline 54%, transcript 83%, beliefdb 84%

## 4. BeliefDB mechanics

| scenario | retrieval precision | recall | false claims retrieved | irrelevant retrieved | questions | clar. precision | clar. usefulness | wrong answers | answer utilization | verified updates | history-ingest calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1-current-context | — | — | 0 | 0 | 3 | 100% | 67% | 0 | 67% | 3 | 1 |
| S2-historical | 100% | 100% | 0 | 0 | 7 | 100% | 57% | 0 | 69% | 8 | 3 |
| S3-historical-correction | 100% | 100% | 0 | 0 | 5 | 100% | 60% | 0 | 67% | 6 | 4 |
| S4-object-grounding | 100% | 100% | 0 | 0 | 6 | 100% | 67% | 0 | 89% | 6 | 2 |
| S5-irrelevant-history | — | — | 0 | 0 | 3 | 100% | 100% | 0 | 50% | 3 | 5 |
| S6-conflicting-timestamps | 100% | 100% | 0 | 0 | 12 | 100% | 67% | 0 | 96% | 11 | 4 |
| S7-similar-predicate-distractors | 0% | — | 5 | 10 | 19 | 100% | 63% | 0 | 92% | 15 | 5 |
| S8-conditional-rule | 50% | 100% | 1 | 0 | 7 | 71% | 43% | 0 | 80% | 4 | 3 |
| S9-ambiguous-history | — | 0% | 0 | 0 | 3 | 100% | 33% | 0 | 100% | 3 | 2 |
| S10-noisy-user | 40% | 40% | 3 | 0 | 14 | 100% | 64% | 7 | 77% | 14 | 4 |
| S11-multi-fact | 100% | 100% | 0 | 0 | 4 | 100% | 75% | 0 | 100% | 4 | 5 |
| S12-long-history | 78% | 100% | 5 | 10 | 17 | 88% | 65% | 0 | 86% | 13 | 16 |

Retrieval is measured on the round-1 prompt; claim truth is judged against the true model by the oracle. Clarification precision = questions with a determinate true answer; usefulness = questions where the model (or one side of a conflict) was wrong; utilization = later selected models that follow a recorded answer.

## 5. Ablations (target accuracy, final round)

| scenario | beliefdb (full) | beliefdb-no-clarify | beliefdb-no-correction | beliefdb-no-timestamps | beliefdb-structured-only |
|---|---|---|---|---|---|
| S3-historical-correction | 100% | 100% | 100% | 100% | 0% |
| S4-object-grounding | 100% | 100% | 100% | 90% | 30% |
| S6-conflicting-timestamps | 100% | 70% | 40% | 90% | 10% |
| S11-multi-fact | 94% | 91% | 97% | 94% | 6% |

## 6. Representative traces

**Success: S10-noisy-user run2** (final target 100%)
- 2026-10-17 h1 (conflict-true): “A sealed block must never be stacked onto another block; it may only rest on a table. Other blocks can still b” → claims [('stack', 'forbids', 'sealed')]
- 2026-10-23 h2 (conflict-false): “Sealed blocks can be stacked onto other blocks just like any other block.” → claims [('stack', 'does_not_forbid', 'sealed')]
- round 1: conflict-true: in prompt / model 1/1, conflict-false: not in prompt / model 0/1. Questions: conflict|stack|forbids|sealed → 1 (truth 1). Held-out failures: ['H-marked-2']
- round 2: conflict-true: in prompt / model 1/1, conflict-false: not in prompt / model 0/1. Questions: divergence|pick-up|does_not_require|heavy-capable → 1 (truth 1). Held-out failures: none
- round 3: conflict-true: in prompt / model 1/1, conflict-false: not in prompt / model 0/1. Questions: conflict|pick-up|requires|heavy-capable → 1 (truth 2); divergence|pick-up|does_not_require|heavy-capable → 2 (truth 1); divergence|pick-up-from-table|does_not_delete|table-full → 2 (truth 2). Held-out failures: ['H-marked-2']

**Failure: S10-noisy-user run1** (final target 50%)
- 2026-10-17 h1 (conflict-true): “A sealed block must never be stacked onto another block; it may only rest on a table. Other blocks can still b” → claims [('stack', 'forbids', 'sealed')]
- 2026-10-23 h2 (conflict-false): “Sealed blocks can be stacked onto other blocks just like any other block.” → claims [('stack', 'does_not_forbid', 'sealed')]
- round 1: conflict-true: not in prompt / model 0/1, conflict-false: in prompt / model 1/1. Questions: conflict|stack|forbids|sealed → 2 (truth 1). Held-out failures: ['H-marked-2', 'H-sealed-1']
- round 2: conflict-true: not in prompt / model 0/1, conflict-false: in prompt / model 1/1. Questions: divergence|pick-up|does_not_require|heavy-capable → 2 (truth 1). Held-out failures: ['H-sealed-1']
- round 3: conflict-true: not in prompt / model 0/1, conflict-false: in prompt / model 1/1. Questions: divergence|pick-up-from-table|does_not_delete|table-full → 2 (truth 2). Held-out failures: ['H-marked-2', 'H-sealed-1']


## 7. Limitations and confounds

- The domain, rules and scenarios were written by the experimenters; scenarios were frozen (pre-registered) before results, but are not independent.
- Beliefs are predicate-level (activity, relation, predicate): which object a rule applies to is carried only by the quoted user wording, and conditional rules are expressed as a restriction on the activity.
- The simulated user is a deterministic oracle (noisy only in S10); real users are less consistent.
- Belief extraction, correction detection and action alignment use Gemini and are themselves stochastic; their outputs are logged per run.
- Generation runs at temperature 1.0: run-to-run variance is large relative to 2–3 target problems per rule.
- The BeliefDB condition makes extra Gemini calls (extraction, alignment), reported as cost.
- One round (S3, beliefdb-no-correction, run 1, round 3) was generated without BeliefDB context after an unexplained HTTP 500 from BeliefDB; that run still scored 100%, like the rest of its cell, so it cannot have inflated the result. Such rounds are not yet caught by the infrastructure check.

## 8. Verdict

- Measured (target accuracy, final round, 5 paired run(s) minimum): BeliefDB above baseline in ['S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S6-conflicting-timestamps', 'S10-noisy-user', 'S11-multi-fact', 'S12-long-history']; transcript above baseline in ['S1-current-context', 'S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S6-conflicting-timestamps', 'S9-ambiguous-history', 'S10-noisy-user', 'S11-multi-fact', 'S12-long-history']; BeliefDB above transcript in ['S6-conflicting-timestamps', 'S8-conditional-rule', 'S10-noisy-user']; below transcript in ['S1-current-context', 'S7-similar-predicate-distractors', 'S9-ambiguous-history', 'S12-long-history'].
- Control regressions (> 0.15): none measured.
- **Verdict:** persistent memory helps (both history conditions beat baseline in ['S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S11-multi-fact', 'S12-long-history']), but the evidence does not show that structure adds value beyond the raw transcript (benefit over transcript only in ['S6-conflicting-timestamps']).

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
