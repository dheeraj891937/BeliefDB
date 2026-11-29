# Independent verification — confirm-v2-20261026

| check | result | detail |
|---|---|---|
| run_inventory | PASS | 400 runs; missing/extra cells: {} |
| all_complete | **FAIL** | {'complete': 398, 'failed': 2} |
| three_rounds_each | PASS |  |
| distinct_entities | PASS | 400 entities |
| spec_is_the_frozen_confirmatory_spec | PASS | experiment_config spec hash d4023462281cd02f |
| truth_rederived_and_matches | PASS | {"H-control-1": "SOLVED", "H-flagged-1": "UNSOLVABLE", "H-flagged-2": "UNSOLVABLE", "H-flagged-3": "SOLVED", "H-heavy-1": "UNSOLVABLE", "H-heavy-2": "UNSOLVABLE |
| scores_recomputed_from_raw_verdicts | PASS | 0 discrepancies [] |
| final_models_reevaluated_from_pddl | PASS | 5174 planner runs; verdict disagreements 0 []; score differences 0 |
| no_heldout_or_truth_leakage | PASS | 0 findings [] |
| sixteen_selection_problems_everywhere | PASS | 0 deviations |
| condition_information_correct | PASS | 0 rounds with the wrong memory |
| transcript_contains_full_history | PASS | 0 runs |
| v2_behaviour_only_in_v2_runs | PASS | 0 runs [] |
| frozen_files_unchanged | PASS | 73 pinned files; changed: [] |
| primary_statistics_reproduce_analysis | PASS | means and decisions identical, permutation p within Monte-Carlo error |

## Recomputed primary statistics (seed 4242; Mann-Whitney as sensitivity check)

| H | scenario | n | means | Δ [95% CI] | Cliff's δ | p perm | p Holm | p MW | supported |
|---|---|---|---|---|---|---|---|---|---|
| H1 | C1-vague-marked | 20/20 | 0.28 / 0.28 | +0.00 [-0.18, +0.18] | -0.09 | 1.0000 | 1.0000 | 0.6014 | no |
| H2 | C2-vague-sealed | 20/20 | 0.53 / 0.78 | -0.25 [-0.45, -0.05] | -0.36 | 0.0466 | 0.0931 | 0.0314 | no |
| H3 | C4-conflict-marked | 20/20 | 0.93 / 0.57 | +0.37 [+0.23, +0.50] | +0.66 | 0.0001 | 0.0002 | 0.0001 | yes |
| H4 | C5-conflict-flagged | 20/20 | 1.00 / 0.42 | +0.57 [+0.38, +0.78] | +0.65 | 0.0000 | 0.0000 | 0.0000 | yes |

**All checks passed: False** — problems: ["all_complete: {'complete': 398, 'failed': 2}"]
