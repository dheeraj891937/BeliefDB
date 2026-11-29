# BeliefDB benefit report

_Updated 2026-10-31 04:28:09 · experiment `confirm-v2-20261026-exploratory` · 12 run(s) × 3 round(s) requested · spec sha256 `d4023462281cd02f`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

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

## 3. Improvement and pre-registered criteria

Benefit = mean paired difference ≥ 0.25 **and** BeliefDB ≥ comparison in ≥ 4/5 runs. Regression (controls S1, S5, S7) = BeliefDB > 0.15 below baseline.

| scenario | BeliefDB − baseline | vs baseline | BeliefDB − transcript | vs transcript | transcript − baseline |
|---|---|---|---|---|---|

Overall (mean of scenario means, target accuracy): 

## 4. BeliefDB mechanics

| scenario | retrieval precision | recall | false claims retrieved | irrelevant retrieved | questions | clar. precision | clar. usefulness | wrong answers | answer utilization | verified updates | history-ingest calls |
|---|---|---|---|---|---|---|---|---|---|---|---|

Retrieval is measured on the round-1 prompt; claim truth is judged against the true model by the oracle. Clarification precision = questions with a determinate true answer; usefulness = questions where the model (or one side of a conflict) was wrong; utilization = later selected models that follow a recorded answer.

## 5. Ablations (target accuracy, final round)

Not run yet (`--ablations`).

## 6. Representative traces

(no BeliefDB runs with history yet)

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
