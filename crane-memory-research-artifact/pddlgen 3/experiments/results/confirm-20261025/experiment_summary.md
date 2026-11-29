# Experiment summary — confirm-20261025

_Updated 2026-10-25 22:48:34 · experiment `confirm-20261025` · 25 run(s) × 3 round(s) requested · spec sha256 `725eb3d8545967c8`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

## Target accuracy (final round)

| scenario | baseline | transcript | beliefdb |
|---|---|---|---|
| S6-conflicting-timestamps | — | 66% | 92% |
| S9-ambiguous-history | — | 37% | 3% |
| S12-long-history | — | 92% | 76% |

## Verdict

- Not enough data: each scenario needs all three main conditions.

Full report: `beliefdb_benefit_report.md`; per-run files `<scenario>/<condition>/run<N>.json`; logs `logs/`.
