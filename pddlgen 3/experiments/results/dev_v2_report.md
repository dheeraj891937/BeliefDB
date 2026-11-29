# BeliefDB v2 — development evidence (exploratory)

Development scenarios D1–D6, held-out set `HeldoutDev/`, 3 rounds. **These data were used to debug, select
features and fit the calibration table, so every number here is exploratory.** Generation failures score 0;
network/infrastructure failures are excluded. Δ and p compare each arm with `transcript` (unpaired
permutation test, 95% bootstrap CI); with 6 runs per cell they are indicative only.

## Planning accuracy (final-round target accuracy; mean [95% CI], n)

| scenario | transcript | v1 | v2 without SELECT | v2 (frozen switch set) | transcript + newest-wins | v2 without SELECT + newest-wins |
|---|---|---|---|---|---|---|
| D1-vague-flagged | 0.00 [0.00, 0.00] n=6 | 0.00 [0.00, 0.00] n=6 | 0.08 [0.00, 0.25] n=6 | 0.92 [0.75, 1.00] n=6 | 0.58 [0.25, 0.92] n=6 | 0.92 [0.75, 1.00] n=6 |
| D2-vague-heavy | 0.67 [0.33, 1.00] n=6 | 0.67 [0.33, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.83 [0.50, 1.00] n=6 | 0.92 [0.75, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 |
| D3-long-history | 0.90 [0.81, 0.98] n=6 | 0.95 [0.90, 1.00] n=6 | 0.90 [0.86, 0.95] n=6 | 0.98 [0.93, 1.00] n=6 | 0.79 [0.50, 0.98] n=6 | 0.98 [0.93, 1.00] n=6 |
| D4-conflict-marked | 0.28 [0.17, 0.33] n=6 | 0.72 [0.50, 0.94] n=6 | 1.00 [1.00, 1.00] n=6 | 0.78 [0.44, 1.00] n=6 | 0.39 [0.11, 0.67] n=6 | 0.89 [0.78, 1.00] n=6 |
| D5-all-in-query | 0.96 [0.93, 1.00] n=6 | 0.96 [0.93, 1.00] n=6 | 0.93 [0.85, 0.98] n=6 | 0.98 [0.94, 1.00] n=6 | — | — |
| D6-irrelevant-history | 0.89 [0.81, 0.96] n=6 | 0.91 [0.85, 0.96] n=6 | 0.94 [0.91, 0.98] n=6 | 0.96 [0.93, 1.00] n=6 | — | — |

## Difference from transcript (Δ [95% CI], permutation p)

| scenario | v1 | v2 without SELECT | v2 (frozen switch set) | transcript + newest-wins | v2 without SELECT + newest-wins |
|---|---|---|---|---|---|
| D1-vague-flagged | +0.00 [+0.00, +0.00] p=1.000 | +0.08 [+0.00, +0.25] p=1.000 | +0.92 [+0.75, +1.00] p=0.002 | +0.58 [+0.25, +0.92] p=0.062 | +0.92 [+0.75, +1.00] p=0.002 |
| D2-vague-heavy | +0.00 [-0.50, +0.50] p=1.000 | +0.33 [+0.00, +0.67] p=0.455 | +0.17 [-0.33, +0.67] p=1.000 | +0.25 [-0.08, +0.67] p=0.453 | +0.33 [+0.00, +0.67] p=0.452 |
| D3-long-history | +0.05 [-0.05, +0.14] p=0.694 | +0.00 [-0.10, +0.10] p=1.000 | +0.07 [-0.02, +0.17] p=0.422 | -0.12 [-0.40, +0.10] p=0.698 | +0.07 [-0.02, +0.17] p=0.423 |
| D4-conflict-marked | +0.44 [+0.17, +0.72] p=0.044 | +0.72 [+0.67, +0.83] p=0.002 | +0.50 [+0.17, +0.78] p=0.037 | +0.11 [-0.17, +0.44] p=0.758 | +0.61 [+0.44, +0.78] p=0.002 |
| D5-all-in-query | +0.00 [-0.06, +0.06] p=1.000 | -0.04 [-0.11, +0.04] p=0.699 | +0.02 [-0.04, +0.07] p=1.000 | — | — |
| D6-irrelevant-history | +0.02 [-0.09, +0.13] p=1.000 | +0.06 [-0.04, +0.15] p=0.515 | +0.07 [-0.02, +0.17] p=0.318 | — | — |

## Control-problem accuracy (final round, mean)

| scenario | transcript | v1 | v2 without SELECT | v2 (frozen switch set) | transcript + newest-wins | v2 without SELECT + newest-wins |
|---|---|---|---|---|---|---|
| D1-vague-flagged | 1.00 | 1.00 | 0.96 | 1.00 | 1.00 | 1.00 |
| D2-vague-heavy | 1.00 | 0.96 | 1.00 | 1.00 | 1.00 | 1.00 |
| D3-long-history | 1.00 | 0.75 | 0.92 | 0.83 | 0.96 | 0.88 |
| D4-conflict-marked | 1.00 | 1.00 | 1.00 | 0.95 | 0.96 | 1.00 |
| D5-all-in-query | 1.00 | 0.96 | 1.00 | 1.00 | — | — |
| D6-irrelevant-history | 1.00 | 1.00 | 1.00 | 1.00 | — | — |

## Belief quality (BeliefDB arms; D1–D4, final round)

| arm | runs | precision | beliefs/run | coverage structured | coverage any | Brier | ECE | distractors excluded |
|---|---|---|---|---|---|---|---|---|
| v1 | 24 | 0.841 | 1.8 | 0.67 | 0.67 | 0.136 | 0.101 | 0/0 |
| v2 without SELECT | 24 | 0.962 | 2.2 | 0.67 | 0.86 | 0.032 | 0.012 | 18/18 |
| v2 (frozen switch set) | 23 | 1.000 | 2.5 | 0.66 | 0.94 | 0.001 | 0.021 | 18/18 |
| v2 without SELECT + newest-wins | 24 | 1.000 | 2.3 | 0.67 | 0.92 | 0.001 | 0.018 | 18/18 |

## Calibration table (fit on development v2 runs, all rounds; frozen)

| category | fitted confidence | dev evidence (true / n) |
|---|---|---|
| in_scope | 0.853 | 98 / 114 |
| unclear | 0.6 | 0 / 0 |
| verified | 0.99 | 182 / 182 |
| clarified | 0.99 | 182 / 182 |

Calibration caveat: almost every presented v2 belief carries confidence 0.85-0.99 and almost all are true, so
Brier/ECE here mainly reflect high precision; with so few false beliefs the reliability table has little
resolution below 0.9. The `unclear` category had no development data and keeps its default.
