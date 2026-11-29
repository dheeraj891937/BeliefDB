# BeliefDB v2 confirmatory analysis (confirm-v2-20261026)

Pre-registration: `v2-prereg-20261026`. Primary outcome: final-round held-out target accuracy (`HeldoutConfirm`). Decision rule (superiority): Holm-adjusted permutation p < 0.05, difference ≥ 0.15, and 95% bootstrap CI above 0. Non-inferiority margin: 0.1.

## Primary: superiority

| id | scenario | comparison | n | means | Δ | 95% CI | p | p (Holm) | Cliff's δ | supported |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | C1-vague-marked | beliefdb-v2 vs transcript | 20/20 | 0.28 / 0.28 | +0.00 | [-0.18, +0.18] | 1.0000 | 1.0000 | -0.09 | no |
| H2 | C2-vague-sealed | beliefdb-v2 vs transcript | 20/20 | 0.53 / 0.78 | -0.25 | [-0.45, -0.05] | 0.0472 | 0.0943 | -0.36 | no |
| H3 | C4-conflict-marked | beliefdb-v2 vs transcript | 20/20 | 0.93 / 0.57 | +0.37 | [+0.23, +0.50] | 0.0000 | 0.0001 | +0.66 | **yes** |
| H4 | C5-conflict-flagged | beliefdb-v2 vs transcript | 20/20 | 1.00 / 0.42 | +0.57 | [+0.38, +0.78] | 0.0000 | 0.0000 | +0.65 | **yes** |

## Primary: non-inferiority (controls)

| id | scenario | comparison | n | means | Δ | 95% CI | non-inferior |
|---|---|---|---|---|---|---|---|
| N1 | C3-long-history | beliefdb-v2 vs transcript | 15/15 | 0.97 / 0.90 | +0.07 | [+0.02, +0.11] | **yes** |
| N2 | C7-all-in-query | beliefdb-v2 vs transcript | 15/15 | 0.93 / 0.96 | -0.03 | [-0.07, +0.01] | **yes** |
| N3 | C8-irrelevant-history | beliefdb-v2 vs transcript | 15/15 | 0.97 / 0.87 | +0.10 | [+0.01, +0.24] | **yes** |
| N4 | C9-distractors-only | beliefdb-v2 vs transcript | 15/15 | 0.90 / 0.89 | +0.02 | [-0.13, +0.13] | no |

## Secondary comparisons (Holm within the secondary family; not confirmatory)

| id | scenario | comparison | n | means | Δ | 95% CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|---|
| S1 | C1-vague-marked | beliefdb-v2 vs beliefdb | 20/12 | 0.28 / 0.33 | -0.05 | [-0.20, +0.12] | 0.6787 | 1.0000 |
| S2 | C2-vague-sealed | beliefdb-v2 vs beliefdb | 20/12 | 0.53 / 0.54 | -0.02 | [-0.22, +0.20] | 1.0000 | 1.0000 |
| S3 | C4-conflict-marked | beliefdb-v2 vs beliefdb | 20/12 | 0.93 / 0.92 | +0.02 | [-0.08, +0.12] | 1.0000 | 1.0000 |
| S4 | C5-conflict-flagged | beliefdb-v2 vs beliefdb | 20/12 | 1.00 / 1.00 | +0.00 | [+0.00, +0.00] | 1.0000 | 1.0000 |
| S5 | C3-long-history | beliefdb-v2 vs beliefdb | 15/12 | 0.97 / 0.93 | +0.04 | [-0.01, +0.09] | 0.2156 | 1.0000 |
| S6 | C6-correction | beliefdb-v2 vs transcript | 12/12 | 0.54 / 0.92 | -0.38 | [-0.54, -0.21] | 0.0027 | 0.0161 |

Pooled (scenario-stratified) beliefdb-v2 − transcript over C1-vague-marked, C2-vague-sealed, C4-conflict-marked, C5-conflict-flagged: weighted Δ +0.173, permutation p 0.0025 (secondary).

## Planning accuracy by scenario and condition (final round)

| scenario | condition | n | target (95% CI) | sd | control | all 13 |
|---|---|---|---|---|---|---|
| C1-vague-marked | transcript | 20 | 0.28 [0.18, 0.40] | 0.25 | 1.00 | 0.82 |
| C1-vague-marked | beliefdb | 12 | 0.33 [0.33, 0.33] | 0.00 | 0.94 | 0.81 |
| C1-vague-marked | beliefdb-v2 | 20 | 0.28 [0.13, 0.45] | 0.36 | 0.96 | 0.81 |
| C2-vague-sealed | transcript | 20 | 0.78 [0.65, 0.90] | 0.30 | 0.80 | 0.88 |
| C2-vague-sealed | beliefdb | 12 | 0.54 [0.42, 0.67] | 0.26 | 0.88 | 0.87 |
| C2-vague-sealed | beliefdb-v2 | 20 | 0.53 [0.38, 0.68] | 0.38 | 0.85 | 0.86 |
| C3-long-history | transcript | 15 | 0.90 [0.86, 0.94] | 0.09 | 0.97 | 0.93 |
| C3-long-history | beliefdb | 12 | 0.93 [0.89, 0.96] | 0.07 | 0.92 | 0.91 |
| C3-long-history | beliefdb-v2 | 15 | 0.97 [0.94, 1.00] | 0.06 | 0.87 | 0.88 |
| C4-conflict-marked | transcript | 20 | 0.57 [0.45, 0.68] | 0.29 | 0.95 | 0.87 |
| C4-conflict-marked | beliefdb | 12 | 0.92 [0.83, 1.00] | 0.15 | 0.96 | 0.97 |
| C4-conflict-marked | beliefdb-v2 | 20 | 0.93 [0.87, 0.98] | 0.14 | 0.99 | 0.97 |
| C5-conflict-flagged | transcript | 20 | 0.42 [0.23, 0.62] | 0.47 | 0.96 | 0.88 |
| C5-conflict-flagged | beliefdb | 12 | 1.00 [1.00, 1.00] | 0.00 | 0.98 | 0.95 |
| C5-conflict-flagged | beliefdb-v2 | 20 | 1.00 [1.00, 1.00] | 0.00 | 0.94 | 0.95 |
| C6-correction | transcript | 12 | 0.92 [0.79, 1.00] | 0.19 | 0.94 | 0.94 |
| C6-correction | beliefdb | 12 | 0.67 [0.54, 0.79] | 0.25 | 0.96 | 0.90 |
| C6-correction | beliefdb-v2 | 12 | 0.54 [0.42, 0.67] | 0.26 | 1.00 | 0.89 |
| C7-all-in-query | transcript | 15 | 0.96 [0.93, 0.99] | 0.05 | 0.97 | 0.96 |
| C7-all-in-query | beliefdb | 8 | 0.90 [0.78, 1.00] | 0.18 | 1.00 | 0.93 |
| C7-all-in-query | beliefdb-v2 | 15 | 0.93 [0.90, 0.96] | 0.07 | 0.98 | 0.95 |
| C8-irrelevant-history | transcript | 15 | 0.87 [0.73, 0.96] | 0.25 | 1.00 | 0.96 |
| C8-irrelevant-history | beliefdb | 8 | 0.88 [0.79, 0.96] | 0.13 | 1.00 | 0.91 |
| C8-irrelevant-history | beliefdb-v2 | 15 | 0.97 [0.94, 0.99] | 0.05 | 1.00 | 0.98 |
| C9-distractors-only | transcript | 15 | 0.89 [0.83, 0.94] | 0.12 | 0.98 | 0.93 |
| C9-distractors-only | beliefdb | 8 | 0.95 [0.88, 1.00] | 0.11 | 1.00 | 0.97 |
| C9-distractors-only | beliefdb-v2 | 15 | 0.90 [0.76, 0.99] | 0.26 | 0.96 | 0.96 |

## Belief quality (BeliefDB conditions; pooled over scenarios with history; final round)

| condition | runs | precision | run-mean precision (95% CI) | beliefs/run | coverage structured | coverage any | Brier | ECE | distractors excluded | relevant wrongly excluded |
|---|---|---|---|---|---|---|---|---|---|---|
| beliefdb | 80 | 0.911 | 0.959 [0.935, 0.980] | 1.4 | 0.62 | 0.62 | 0.080 | 0.040 | 0/0 | 0/0 |
| beliefdb-v2 | 121 | 0.984 | 0.989 [0.973, 1.000] | 1.6 | 0.62 | 1.00 | 0.013 | 0.011 | 87/87 | 0/189 |

Run-level precision beliefdb-v2 − beliefdb: Δ +0.030, 95% CI [+0.004, +0.056], permutation p 0.0209 (secondary).

## Reliability (confidence bins → observed accuracy)

- beliefdb: [0.9, 1.0) n=112 conf 0.95 → acc 0.91
- beliefdb-v2: [0.8, 0.9) n=5 conf 0.86 → acc 0.60; [0.9, 1.0) n=188 conf 0.99 → acc 0.99

## Exclusions

| cell | complete | generation failures (scored 0) | infrastructure (excluded) | still running |
|---|---|---|---|---|
| C1-vague-marked|transcript | 20 | 0 | 0 | 0 |
| C1-vague-marked|beliefdb | 12 | 0 | 0 | 0 |
| C1-vague-marked|beliefdb-v2 | 20 | 0 | 0 | 0 |
| C2-vague-sealed|transcript | 20 | 0 | 0 | 0 |
| C2-vague-sealed|beliefdb | 12 | 0 | 0 | 0 |
| C2-vague-sealed|beliefdb-v2 | 20 | 0 | 0 | 0 |
| C3-long-history|transcript | 15 | 0 | 0 | 0 |
| C3-long-history|beliefdb | 12 | 0 | 0 | 0 |
| C3-long-history|beliefdb-v2 | 15 | 0 | 0 | 0 |
| C4-conflict-marked|transcript | 20 | 0 | 0 | 0 |
| C4-conflict-marked|beliefdb | 12 | 0 | 0 | 0 |
| C4-conflict-marked|beliefdb-v2 | 20 | 0 | 0 | 0 |
| C5-conflict-flagged|transcript | 20 | 0 | 0 | 0 |
| C5-conflict-flagged|beliefdb | 12 | 0 | 0 | 0 |
| C5-conflict-flagged|beliefdb-v2 | 20 | 0 | 0 | 0 |
| C6-correction|transcript | 12 | 0 | 0 | 0 |
| C6-correction|beliefdb | 12 | 0 | 0 | 0 |
| C6-correction|beliefdb-v2 | 12 | 0 | 0 | 0 |
| C7-all-in-query|transcript | 15 | 0 | 0 | 0 |
| C7-all-in-query|beliefdb | 8 | 0 | 0 | 0 |
| C7-all-in-query|beliefdb-v2 | 15 | 0 | 0 | 0 |
| C8-irrelevant-history|transcript | 14 | 1 | 0 | 0 |
| C8-irrelevant-history|beliefdb | 8 | 0 | 0 | 0 |
| C8-irrelevant-history|beliefdb-v2 | 15 | 0 | 0 | 0 |
| C9-distractors-only|transcript | 15 | 0 | 0 | 0 |
| C9-distractors-only|beliefdb | 8 | 0 | 0 | 0 |
| C9-distractors-only|beliefdb-v2 | 14 | 1 | 0 | 0 |
