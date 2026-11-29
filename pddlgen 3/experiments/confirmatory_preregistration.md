# Confirmatory pre-registration — BeliefDB vs. transcript memory

Written 2026-10-25 **before any confirmatory run**. Experiment id: `confirm-20261025`.
Planning data (pilot): `experiments/results/benefit-full` — used only for diagnosis and sample-size
planning; **excluded** from every confirmatory test.

## Question
Does structured persistent belief tracking (BeliefDB) produce more accurate PDDL domains than ordinary
conversation history (transcript), and in which scenario types?

## System under test (frozen)
Code and build as of this document (sha256 prefixes):

| file | sha256 |
|---|---|
| main.py | 3614bf45ca209634 |
| clarification.py | fc4e945a2ad0a31f |
| prompt.py | 81308fcb4a0fc4bb |
| belief_parser.py | 74eaae58c015895c |
| relation_registry.py | ec689bbe86b99438 |
| ground_truth_oracle.py | 03293764984cfc7d |
| memory_experiment.py | 714c6fb9aba5c4d3 |
| accuracy.py | e237b72c37faae4c |
| pddl_validation.py | f469905a7f7c76be |
| round_generator.py | 262d9a2df4c2b6ad |
| gemini_client.py | 906898311003192a |
| experiments/memory_scenarios.json (spec v2) | 725eb3d8545967c8 |
| experiments/confirmatory_analysis.py | a24033f1ba25bfc8 |
| BeliefDB/build/libs/beliefdb-1.0-SNAPSHOT.jar | 46f44c741ec999ba |

Changes since the pilot are **bug fixes only**, made before this document:
1. BeliefDB returned HTTP 500 ("Could not initialize proxy — no session") when an open divergence referenced
   a belief archived after the last scan (e.g. the losing side of a conflict the human just resolved).
   Reproduced deterministically; fixed by loading divergence beliefs inside the transaction (`GroundingService`).
2. PDDLGen silently generated a round **without** BeliefDB context when BeliefDB failed; such rounds (and
   failed agent-world updates) are now recorded as infrastructure failures, so the run is retried.

No change was made to address the S9/S12 weaknesses found in the pilot (vague statements yield no beliefs;
look-alike out-of-scope statements pass the predicate relevance filter). The system is tested as is.

## Conditions (unchanged from the pre-registered benefit evaluation)
- **transcript:** current query + raw text of every earlier-session statement (dated, oldest first).
- **beliefdb:** current query + BeliefDB (structured beliefs, timestamps, correction-gated revision,
  open conflicts, relevance filter, ≤3 clarification questions/round to a deterministic simulated user
  answering from the true PDDL without an LLM).

Identical: model gemini-3.6-flash, current query, 6 candidates/round, ≤3 generation attempts, parent
selection on 16 selection problems, 13 held-out problems never shown to the generator, 3 rounds per run.
The baseline condition is not needed for this question and is not run.

## Hypotheses (primary outcome: final-round held-out target accuracy of the selected model, per run)
| id | scenario | role | expectation from pilot |
|---|---|---|---|
| **H1** | S6 conflicting statements | **primary** | BeliefDB > transcript |
| H2 | S12 long history with look-alike distractors | secondary | transcript > BeliefDB |
| H3 | S9 vague history | secondary | transcript > BeliefDB |

## Statistical analysis (implemented in `experiments/confirmatory_analysis.py`, validated on the pilot)
- Unit: one independent run (fresh workspace, fresh BeliefDB entity). Conditions are **independent samples**;
  tests are **unpaired**. (The earlier report's "paired by run index" analysis was not a true pairing.)
- Test: two-sided permutation test on the difference in means (BeliefDB − transcript), 100,000 Monte Carlo
  permutations, seed 20261025.
- α = 0.05 for H1. H2 and H3 form a secondary family, Holm-corrected at family-wise α = 0.05.
- Effect sizes: difference in means with 95% percentile bootstrap CI (20,000 resamples); Cliff's δ with
  95% bootstrap CI.
- **Decision rule** per hypothesis: "<winner> wins (confirmed)" only if (adjusted) p < α **and** |Δ| ≥ 0.15
  **and** the 95% CI excludes 0; otherwise "inconclusive".
- Exploratory only: stratified (scenario-aware) pooled permutation test; per-round trajectories; mechanism
  counts (questions, conflicts, distractors/stale statements in the prompt); cost.

## Sample size
`experiments/confirmatory_power.py` (pilot-based posterior-predictive "assurance", Dirichlet(+0.5) per
condition, the planned test): S6 n=25 → 0.84 (n=20 → 0.80); S12 n=25 → 0.84 at α=0.025; S9 n=15 → 0.83
at α=0.025. **Runs per condition: S6 25, S12 25, S9 15** (130 runs, 390 rounds).

## Data handling rules (fixed in advance)
- Infrastructure failures (network/DNS/TLS/timeouts, BeliefDB unavailable or 5xx, a statement not stored,
  action alignment failed, a round without BeliefDB context) → the attempt is discarded and the run is
  rerun with a fresh entity, up to 4 attempts; still failing → excluded and reported.
- Generation failure (no valid candidate batch after 3 attempts) → run scored 0 and reported.
- Invalid model on held-out problems (planner error) → those problems count as failures.
- No run is rerun or excluded for any other reason; no interim looks at the outcome before completion.

## Command
```bash
cd "pddlgen 3"
BELIEFDB_BASE_URL=http://localhost:8081 systemd-inhibit --what=sleep:idle \
  .venv/bin/python memory_experiment.py --scenarios S6-conflicting-timestamps,S12-long-history,S9-ambiguous-history \
  --conditions transcript,beliefdb --runs 25 --runs-override S9-ambiguous-history=15 --rounds 3 \
  --workers 8 --experiment-id confirm-20261025
.venv/bin/python experiments/confirmatory_analysis.py --experiment-id confirm-20261025
```
