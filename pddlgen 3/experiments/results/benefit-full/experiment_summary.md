# Experiment summary — benefit-full

_Updated 2026-10-25 20:33:04 · experiment `benefit-full` · 5 run(s) × 3 round(s) requested · spec sha256 `725eb3d8545967c8`. Measured values only; *Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._

## Target accuracy (final round)

| scenario | baseline | transcript | beliefdb |
|---|---|---|---|
| S1-current-context | 93% | 98% | 93% |
| S2-historical | 33% | 93% | 93% |
| S3-historical-correction | 0% | 100% | 100% |
| S4-object-grounding | 70% | 100% | 100% |
| S5-irrelevant-history | 96% | 96% | 96% |
| S6-conflicting-timestamps | 60% | 70% | 100% |
| S7-similar-predicate-distractors | 97% | 94% | 89% |
| S8-conditional-rule | 100% | 70% | 90% |
| S9-ambiguous-history | 0% | 40% | 0% |
| S10-noisy-user | 40% | 50% | 70% |
| S11-multi-fact | 29% | 94% | 94% |
| S12-long-history | 29% | 91% | 77% |

## Verdict

- Measured (target accuracy, final round, 5 paired run(s) minimum): BeliefDB above baseline in ['S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S6-conflicting-timestamps', 'S10-noisy-user', 'S11-multi-fact', 'S12-long-history']; transcript above baseline in ['S1-current-context', 'S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S6-conflicting-timestamps', 'S9-ambiguous-history', 'S10-noisy-user', 'S11-multi-fact', 'S12-long-history']; BeliefDB above transcript in ['S6-conflicting-timestamps', 'S8-conditional-rule', 'S10-noisy-user']; below transcript in ['S1-current-context', 'S7-similar-predicate-distractors', 'S9-ambiguous-history', 'S12-long-history'].
- Control regressions (> 0.15): none measured.
- **Verdict:** persistent memory helps (both history conditions beat baseline in ['S2-historical', 'S3-historical-correction', 'S4-object-grounding', 'S11-multi-fact', 'S12-long-history']), but the evidence does not show that structure adds value beyond the raw transcript (benefit over transcript only in ['S6-conflicting-timestamps']).

Full report: `beliefdb_benefit_report.md`; per-run files `<scenario>/<condition>/run<N>.json`; logs `logs/`.
