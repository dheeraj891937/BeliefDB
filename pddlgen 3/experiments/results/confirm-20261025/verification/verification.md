# Independent verification — confirm-20261025

Re-derived from raw files, the planner and the spec; shares no code with the original analysis.

| check | result | detail |
|---|---|---|
| run_inventory | PASS | 130 runs; cells {('S12-long-history', 'beliefdb'): 25, ('S12-long-history', 'transcript'): 25, ('S6-conflicting-timestamps', 'beliefdb'): 25, ('S6-con |
| all_complete | PASS | Counter({'complete': 130}) |
| three_rounds_each | PASS |  |
| distinct_entities | PASS | 130 entities |
| workspace_per_run | PASS | 130 workspace folders for 130 runs |
| no_recorded_infrastructure_errors | PASS | 0 runs with infra_errors |
| no_planner_errors_on_heldout | PASS | 0 runs with an invalid model in some round |
| truth_rederived | PASS | {"H-control-1": "SOLVED", "H-flagged-1": "UNSOLVABLE", "H-flagged-2": "UNSOLVABLE", "H-flagged-3": "SOLVED", "H-heavy-1": "UNSOLVABLE", "H-heavy-2": " |
| truth_matches_experiment_config | PASS | re-run planner verdicts == recorded truth |
| scores_recomputed_from_raw_verdicts | PASS | 0 discrepancies across 130 runs [] |
| no_heldout_or_truth_leakage | PASS | 0 findings [] |
| sixteen_selection_problems_everywhere | PASS | 0 deviations |
| condition_information_correct | PASS | 0 rounds with wrong information (beliefdb: BeliefDB context only; transcript: history only) |
| transcript_contains_full_history | PASS | 0 runs |
| frozen_files_unchanged | PASS | 14 pinned files, changed: [] |
| final_models_reevaluated_from_pddl | PASS | 1690 planner runs (130 runs x 13 held-out); verdict disagreements: 0; runs whose score differs: 0 [] |
| reboot_damaged_runs_reverified | PASS | 2 runs lost round-3 log files (2 accuracy logs); round-3 selection recomputed from the PDDL files and matches the recorded choice in 2/2 |
| statistics_reproduce_original | PASS | means, effect sizes, decisions identical; p-values agree within Monte-Carlo error |
| conditions_independent_samples | PASS | no workspace/entity shared between conditions; unpaired test is the right design |

## Recomputed statistics (different seed, 200k permutations; Mann-Whitney as sensitivity check)

| H | scenario | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ [95% CI] | Cliff's δ [95% CI] | p (perm) | p (Holm) | p (Mann-Whitney) | perfect runs B / T | decision |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | S6-conflicting-timestamps | 0.92 ± 0.19 (25) | 0.66 ± 0.28 (25) | +0.26 [+0.14, +0.38] | +0.49 [+0.24, +0.72] | 0.0011 | 0.0011 | 0.0006 | 84% / 36% | BeliefDB wins (confirmed) |
| H2 | S12-long-history | 0.76 ± 0.18 (25) | 0.92 ± 0.10 (25) | -0.16 [-0.24, -0.08] | -0.53 [-0.76, -0.26] | 0.0005 | 0.0010 | 0.0008 | 20% / 56% | transcript wins (confirmed) |
| H3 | S9-ambiguous-history | 0.03 ± 0.13 (15) | 0.37 ± 0.30 (15) | -0.33 [-0.50, -0.17] | -0.60 [-0.87, -0.33] | 0.0015 | 0.0015 | 0.0008 | 0% / 7% | transcript wins (confirmed) |

**All checks passed: True**
