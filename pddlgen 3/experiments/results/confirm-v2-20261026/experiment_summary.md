# Experiment summary — confirm-v2-20261026

_Updated 2026-10-31 03:57:23 · experiment `confirm-v2-20261026` · 20 run(s) × 3 round(s) requested · spec sha256 `d4023462281cd02f`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

## Target accuracy (final round)

| scenario | baseline | transcript | beliefdb |
|---|---|---|---|
| C1-vague-marked | — | 28% | 33% |
| C2-vague-sealed | — | 78% | 54% |
| C3-long-history | — | 90% | 93% |
| C4-conflict-marked | — | 57% | 92% |
| C5-conflict-flagged | — | 42% | 100% |
| C6-correction | — | 92% | 67% |
| C7-all-in-query | — | 96% | 90% |
| C8-irrelevant-history | — | 87% | 88% |
| C9-distractors-only | — | 89% | 95% |

## Verdict

- Not enough data: each scenario needs all three main conditions.

Full report: `beliefdb_benefit_report.md`; per-run files `<scenario>/<condition>/run<N>.json`; logs `logs/`.
