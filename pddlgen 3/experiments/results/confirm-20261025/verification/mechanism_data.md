# Mechanism diagnosis — computed evidence (interpretation is in the report)

## A. Rules implemented by the final selected model (parsed from its PDDL)

**S6-conflicting-timestamps**

| rule | condition | value counts |
|---|---|---|
| sealed | transcript | {'missing': 14, 'correct': 6, 'both_objects': 1, 'wrong_object': 1, 'via_lifting': 3} |
| sealed | beliefdb | {'correct': 21, 'missing': 2, 'both_objects': 2} |

**S12-long-history**

| rule | condition | value counts |
|---|---|---|
| sealed | transcript | {'correct': 18, 'both_objects': 7} |
| sealed | beliefdb | {'correct': 16, 'missing': 4, 'both_objects': 4, 'wrong_object': 1} |
| marked | transcript | {'correct': 22, 'missing': 1, 'both_objects': 2} |
| marked | beliefdb | {'correct': 20, 'missing': 4, 'via_lifting': 1} |
| flagged_pickup | transcript | {'yes': 24, 'no': 1} |
| flagged_pickup | beliefdb | {'yes': 20, 'no': 5} |
| flagged_putdown | transcript | {'yes': 25} |
| flagged_putdown | beliefdb | {'yes': 22, 'no': 3} |
| marked_blocks_lifting | transcript | {'allowed': 23, 'forbidden': 2} |
| marked_blocks_lifting | beliefdb | {'allowed': 11, 'forbidden': 14} |

**S9-ambiguous-history**

| rule | condition | value counts |
|---|---|---|
| flagged_pickup | transcript | {'no': 13, 'yes': 2} |
| flagged_pickup | beliefdb | {'no': 14, 'yes': 1} |
| flagged_putdown | transcript | {'some': 1, 'no': 7, 'yes': 7} |
| flagged_putdown | beliefdb | {'no': 14, 'yes': 1} |

## B. Validity check of the static analysis (S6, both conditions, 50 runs)

Prediction from the model's rule alone: correct -> 1.0; also forbids stacking onto sealed -> 0.5 (fails H-sealed-2); no rule -> 0.5 (passes H-sealed-2 by default, fails H-sealed-1); rule on the wrong block -> 0.

| sealed rule in final model | runs | observed target scores |
|---|---|---|
| both_objects | 3 | {0.5: 3} |
| correct | 27 | {1.0: 27} |
| missing | 16 | {0.5: 16} |
| via_lifting | 3 | {1.0: 3} |
| wrong_object | 1 | {0.0: 1} |

Predicted score matches the observed score in 50 of 50 runs with a predictable status.

## C. S6 (contradicting statements) — BeliefDB pipeline per run

| extraction | open conflict (round 1) | conflict question | answer truthful | runs | mean target | perfect runs |
|---|---|---|---|---|---|---|
| conflict-true: stack forbids sealed / conflict-false: stack does_not_forbid sealed | True | True | True | 25 | 0.92 | 21 |

S6 final-model sealed-rule status by condition and score:

| condition | sealed rule in model | runs | mean target |
|---|---|---|---|
| transcript | both_objects | 1 | 0.50 |
| transcript | correct | 6 | 1.00 |
| transcript | missing | 14 | 0.50 |
| transcript | via_lifting | 3 | 1.00 |
| transcript | wrong_object | 1 | 0.00 |
| beliefdb | both_objects | 2 | 0.50 |
| beliefdb | correct | 21 | 1.00 |
| beliefdb | missing | 2 | 0.50 |

## D. S12 (long history with look-alike distractors) — BeliefDB pipeline

| statement | claims extracted (counts over 25 runs) | reached the prompt (round 1) |
|---|---|---|
| current: One more rule for the crane system: never stack anything on  | {'stack forbids marked': 25} | {'in_prompt': 25} |
| distractor: In the warehouse simulator we built last month, marked palle | {'pick-up forbids marked': 25} | {'in_prompt': 25} |
| outdated: About flagged tables: you just can't put blocks down on a fl | {'put-down forbids flagged, pick-up does_not_forbid flagged': 22}; {'put-down-on-table forbids flagged, pick-up-from-table does_not_forbid flagged': 3} | {'in_prompt': 25} |
| distractor: In that warehouse simulator, flagged shelves could still be  | {'load does_not_forbid flagged, unload does_not_forbid flagged': 25} | {'in_prompt': 25} |
| current: Correction to what I said about flagged tables: I was wrong. | {'pick-up forbids flagged': 18}; {'pick-up forbids flagged, put-down forbids flagged': 4}; {'pick-up-from-table forbids flagged, put-down-on-table forbids flagged': 3} | {'in_prompt': 25} |
| distractor: For the warehouse simulator, sealed crates were allowed to b | {'stack does_not_forbid sealed': 25} | {'not_in_prompt': 25} |
| current: A sealed block must never be stacked onto another block; it  | {'stack forbids sealed': 25} | {'in_prompt': 25} |

Questions asked in S12 BeliefDB runs (rounds hitting the 3-question cap: 14/75):

| question | answer | truth determinate | count |
|---|---|---|---|
| conflict|stack|does_not_forbid|sealed | truthful | determinate | 25 |
| divergence|pick-up|does_not_forbid|marked | truthful | determinate | 19 |
| conflict|pick-up|forbids|marked | truthful | determinate | 11 |
| divergence|pick-up|does_not_require|heavy-capable | truthful | determinate | 11 |
| divergence|pick-up|does_not_delete|table-full | truthful | not-sure | 8 |
| divergence|stack|does_not_forbid|sealed | truthful | determinate | 6 |
| divergence|stack|does_not_forbid|marked | truthful | determinate | 6 |
| divergence|put-down|does_not_forbid|flagged | truthful | determinate | 4 |
| divergence|pick-up|does_not_delete|table-full | truthful | determinate | 4 |
| divergence|pick-up|does_not_forbid|flagged | truthful | not-sure | 3 |
| divergence|pick-up|does_not_forbid|flagged | truthful | determinate | 3 |
| divergence|pick-up-from-table|does_not_forbid|flagged | truthful | determinate | 2 |

S12: does forbidding pick-up of marked blocks (the distractor's claim) go with failing H-marked-2 (moving a marked block)?

| condition | forbids lifting marked | fails H-marked-2 | ... | Fisher p |
|---|---|---|---|---|
| transcript | forbidden: fail 2, pass 0 | allowed: fail 2, pass 21 | | 0.0200 |
| beliefdb | forbidden: fail 14, pass 0 | allowed: fail 0, pass 11 | | 0.0000 |

S12 failed target problems by condition (count of runs):

- transcript: {'H-sealed-2': 7, 'H-marked-1': 1, 'H-marked-3': 1, 'H-marked-2': 4, 'H-flagged-1': 1}
- beliefdb: {'H-marked-2': 14, 'H-flagged-1': 5, 'H-flagged-2': 3, 'H-sealed-1': 5, 'H-sealed-2': 5, 'H-marked-1': 5, 'H-marked-3': 5}

## E. S9 (vague history)

- Claims extracted from the vague statement across the 15 BeliefDB runs: {(): 15}
- BeliefDB round-1 prompts that mention 'flagged' in the grounded context: 0/15
- Clarification questions asked in S9 BeliefDB runs (45 rounds): 3

| condition | flagged restriction on pick-up | flagged restriction on put-down | runs | mean target |
|---|---|---|---|---|
| transcript | no | no | 6 | 0.08 |
| transcript | no | some | 1 | 0.50 |
| transcript | no | yes | 6 | 0.50 |
| transcript | yes | no | 1 | 0.50 |
| transcript | yes | yes | 1 | 1.00 |
| beliefdb | no | no | 13 | 0.00 |
| beliefdb | no | yes | 1 | 0.50 |
| beliefdb | yes | no | 1 | 0.00 |

Pilot no-memory baseline for S9 (separate experiment, 5 runs): mean target 0.00.

## F. S12 BeliefDB: pick-up-forbids-marked over rounds (distractor-induced over-generalisation)

| round | selected models forbidding lifting a marked block | prompt still carries the 'pick-up forbids marked' belief | grounded divergence questions about marked asked |
|---|---|---|---|
| 1 | 14/25 | 25/25 | 0 |
| 2 | 17/25 | 25/25 | 16 |
| 3 | 14/25 | 14/25 | 20 |

## G. Control-problem accuracy by condition (final round; exploratory)

| scenario | transcript | BeliefDB |
|---|---|---|
| S6-conflicting-timestamps | 0.97 | 0.97 |
| S12-long-history | 0.99 | 1.00 |
| S9-ambiguous-history | 1.00 | 1.00 |

## H. S12 BeliefDB: runs whose final model lacks several rules

| run | rules missing in final model | questions in round 1 | round-1 questions at the cap (3) | final target |
|---|---|---|---|---|
| 12 | ['flagged_pickup', 'flagged_putdown'] | 1 | False | 0.57 |
| 17 | ['sealed', 'marked', 'flagged_pickup'] | 1 | False | 0.43 |
| 20 | ['sealed', 'marked', 'flagged_pickup'] | 1 | False | 0.43 |
| 5 | ['flagged_pickup', 'flagged_putdown'] | 1 | False | 0.57 |
| 8 | ['sealed', 'marked'] | 1 | False | 0.57 |

## I. Supporting checks

- S9: final models restricting put-down on flagged tables: transcript 8/15, BeliefDB 1/15 (Fisher exact p = 0.0142). The two conditions differ only in whether the vague sentence reaches the prompt.
- S12 failed target problems (run x problem): transcript 14, BeliefDB 42 (excess 28); H-marked-2 alone accounts for 10 of the excess. Mean difference BeliefDB - transcript: -0.160 with all 7 target problems, -0.120 without H-marked-2.
- S6 transcript runs scoring 1.0 through an alternative sealed rule (sealed blocks need a heavy-capable crane to be lifted): 3 runs; their control accuracy = [0.75, 0.75, 0.75].

BeliefDB state of the 'pick-up forbids marked' distractor (queried from BeliefDB) vs final model:

| belief state at the end of the run | final model lifting of marked blocks | runs |
|---|---|---|
| distractor active, never questioned | forbidden | 12 |
| distractor active, true belief set aside as CONFLICTING | forbidden | 2 |
| distractor archived, true belief confirmed | allowed | 11 |

## J. Sensitivity analysis (exploratory): accuracy over all 13 held-out problems

| scenario | BeliefDB mean (n) | transcript mean (n) | Δ | p (permutation, 100k) | same conclusion as target-only? |
|---|---|---|---|---|---|
| S6-conflicting-timestamps | 0.957 (25) | 0.920 (25) | +0.037 | 0.0186 | yes |
| S12-long-history | 0.862 (25) | 0.948 (25) | -0.086 | 0.0006 | yes |
| S9-ambiguous-history | 0.831 (15) | 0.882 (15) | -0.051 | 0.0190 | yes |
