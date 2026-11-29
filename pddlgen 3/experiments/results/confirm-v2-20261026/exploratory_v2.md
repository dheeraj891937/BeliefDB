# Exploratory analyses — confirm-v2-20261026

**Not pre-registered.** Explanations and sensitivity checks; not confirmatory evidence.

## 1. Sensitivity: v2 vs transcript with a belief-free 'newest candidate wins' tie-break

| scenario | v2 n / mean | transcript (original) n / mean | transcript-newest n / mean | Δ v2 − newest [95% CI] | p (perm) | Cliff's δ |
|---|---|---|---|---|---|---|
| C1-vague-marked | 20 / 0.28 | 20 / 0.28 | 12 / 0.39 | -0.11 [-0.38, +0.17] | 0.5302 | -0.15 |
| C2-vague-sealed | 20 / 0.53 | 20 / 0.78 | 12 / 0.54 | -0.02 [-0.26, +0.22] | 1.0000 | -0.02 |
| C3-long-history | 15 / 0.97 | 15 / 0.90 | 12 / 0.90 | +0.07 [+0.01, +0.12] | 0.0438 | +0.40 |
| C4-conflict-marked | 20 / 0.93 | 20 / 0.57 | 12 / 0.42 | +0.52 [+0.29, +0.72] | 0.0000 | +0.70 |
| C5-conflict-flagged | 20 / 1.00 | 20 / 0.42 | 12 / 0.62 | +0.38 [+0.17, +0.62] | 0.0010 | +0.50 |

## 2. Selection mechanism

Final model generated after round 1 (i.e. not a round-1 model carried through as a parent), and, for v2,
rounds in which the belief-consistency score chose a different first parent than the original tie-break.

| condition | runs | final model from round ≥ 2 | rounds where SELECT changed parent 1 | rounds with a tie to break |
|---|---|---|---|---|
| beliefdb | 96 | 4/96 | 0 | 262 |
| beliefdb-v2 | 151 | 67/151 | 116 | 411 |
| transcript | 151 | 8/151 | 0 | 438 |
| transcript-newest-tiebreak | 60 | 60/60 | 118 | 173 |

## 3. Most-failed held-out problems (final round, all scenarios)

| condition | runs | failures per problem (top 6) |
|---|---|---|
| beliefdb | 96 | H-sealed-2 22, H-sealed-3 18, H-marked-2 17, H-marked-1 13, H-marked-3 13, H-heavy-1 10 |
| beliefdb-v2 | 151 | H-sealed-2 42, H-marked-2 38, H-sealed-3 31, H-marked-1 14, H-marked-3 14, H-heavy-1 9 |
| transcript | 151 | H-marked-2 36, H-sealed-3 31, H-marked-1 30, H-marked-3 30, H-sealed-2 21, H-flagged-1 19 |
| transcript-newest-tiebreak | 60 | H-marked-1 17, H-marked-3 17, H-marked-2 14, H-sealed-3 14, H-sealed-1 11, H-flagged-1 9 |

## 4. Clarification dialogue (BeliefDB conditions)

| condition | runs | questions/run | by kind | verify answers yes/no/unsure | vague answered |
|---|---|---|---|---|---|
| beliefdb | 96 | 1.6 | {'divergence': 108, 'conflict': 46} | 0/0/0 | 0 |
| beliefdb-v2 | 151 | 1.7 | {'vague': 60, 'divergence': 37, 'verify': 138, 'conflict': 21} | 130/8/0 | 60 |

## 5. Cost per run (Gemini calls, wall-clock latency)

| condition | runs | calls/run | latency s/run |
|---|---|---|---|
| beliefdb | 96 | 9.6 | 368 |
| beliefdb-v2 | 151 | 10.6 | 365 |
| transcript | 151 | 3.4 | 309 |
| transcript-newest-tiebreak | 60 | 3.3 | 293 |

