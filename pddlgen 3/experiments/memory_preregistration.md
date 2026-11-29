# Pre-registration — BeliefDB benefit evaluation

Written 2026-10-18, **before** any result under scenario spec v2 exists.
Spec: `experiments/memory_scenarios.json` (version 2, sha256 prefix `725eb3d8545967c8`).
Domain: `Domains/crane-memory` (true model + 16 selection problems + 13 held-out problems; this line
originally said 15 by a counting mistake -- corrected 2026-10-25, the problem set itself is unchanged).
A validation pilot may change infrastructure (bugs in evaluation, logging, clarification paths); it may **not**
change the scenarios, held-out problems, conditions, metrics or criteria below. Any change after the pilot is
listed in the report's "Deviations" section with its reason.

Pre-pilot correction (before any v2 result): selection problems P3 and P13 (heavy blocks with no
heavy-capable crane) were removed because `--verify-domain` showed they let parent selection teach the
heavy rule, which would confound S8. Selection still rewards *not* over-generalising the heavy rule
(light blocks with ordinary cranes); that is inherent to the base problems and is reported as a limitation.

## Conditions
| condition | gets |
|---|---|
| baseline | current query only |
| transcript | current query + the raw text of every earlier-session statement (dated, oldest first) |
| beliefdb | current query + BeliefDB: structured beliefs with confidence and timestamps, correction-gated revision, open-conflict tracking, relevance filter, clarification questions (≤3/round) to a simulated user |

Ablations (BeliefDB with one capability removed), on S3, S4, S6, S11:
`beliefdb-no-clarify` (0 questions), `beliefdb-no-correction` (plain later-wins revision, no conflicts),
`beliefdb-no-timestamps` (history ingested in shuffled order at the same time, no dates shown),
`beliefdb-structured-only` (no quoted user wording in the prompt).

Identical across conditions: model (gemini-3.6-flash), current query, generation budget (6 candidates,
≤3 attempts per round), parent selection, 16 selection problems, held-out problems. The generator never
sees the true model or held-out problems; the simulated user answers from the true PDDL without an LLM.

## Primary outcome
Held-out **target** accuracy of the selected model (the problems that need the scenario's rules),
final round (round 3), mean ± sd over 5 runs. Planner errors (invalid models) count as failures for the
primary outcome and are also reported separately.

## Success criteria
- **Benefit over X** in a scenario: mean difference ≥ 0.25 **and** BeliefDB ≥ X in at least 4 of 5 runs
  (paired by run index).
- **No regression** on controls S1, S5, S7: BeliefDB target and control accuracy not more than 0.15 below
  baseline (mean).
- **Overall verdict**:
  - *Structured memory adds value beyond conversation history* only if BeliefDB shows benefit over
    **transcript** in ≥ 2 of S3, S6, S10, S11, S12 with no control regression.
  - *Persistent memory helps but structure does not add beyond history* if BeliefDB and transcript both
    show benefit over baseline but BeliefDB does not beat transcript.
  - Otherwise: no evidence of benefit.

## Predictions (stated in advance; may be wrong)
| scenario | prediction |
|---|---|
| S1, S5 | all conditions equal (ceiling); no regression |
| S2, S4, S11 | baseline low; transcript ≈ BeliefDB high (both carry the statement) |
| S3 correction | transcript sometimes follows the outdated half; BeliefDB ≥ transcript, modest gain |
| S6 conflict | transcript tends to "latest wins" (wrong); BeliefDB with clarification higher |
| S7 distractors | baseline ≈ BeliefDB at ceiling; transcript may be misled (lower) |
| S8 conditional | flat beliefs may over-generalise; transcript ≥ BeliefDB |
| S9 ambiguous | little benefit for any condition |
| S10 noisy user | BeliefDB below its S6 level; may fall below transcript |
| S12 long history | BeliefDB ≥ transcript (relevance filtering), small |

## Secondary metrics
Held-out control accuracy; invalid-model rate (planner errors on held-out); object-grounding accuracy
(H-marked-2, H-sealed-2); historical-claim retrieval precision/recall and stale-claim rate (claim truth
judged against the true model by the oracle); clarification precision (questions with a determinate true
answer), usefulness (questions where the model was wrong), utilization (later model follows the answer);
latency per round; Gemini calls and tokens per round.
