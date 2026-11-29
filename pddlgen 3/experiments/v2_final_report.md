# BeliefDB v2: final report (confirmatory experiment `confirm-v2-20261026`)

Written 2026-10-31, after the pre-registered run finished. Pre-registration: `v2_preregistration.md` / `.json`
(`v2-prereg-20261026`), frozen 2026-10-26 03:30, manifest `v2_freeze_manifest.json` (73 files, all unchanged
at verification). Deviations are logged in `v2_preregistration_addendum.md`.

## 1. Conclusion

**BeliefDB v2 is not generally better than transcript memory.** The pre-registered test supports two of four
superiority hypotheses (both about contradicting statements), does not support the two about vague
statements, and leaves one of four non-inferiority checks inconclusive.

| | confirmed |
|---|---|
| v2 beats transcript when earlier statements **contradict each other** (C4, C5) | **yes**, large (+0.37, +0.57) |
| v2 beats transcript on **vague** statements (C1, C2) | **no** (C1 equal; C2 worse, −0.25, not significant after Holm) |
| v2 stays non-inferior to transcript on simple controls | **3 of 4** (C3, C7, C8 yes; C9 inconclusive) |
| v2 beliefs are more precise and better calibrated than v1's | **yes** (secondary) |
| v2 plans better than v1 | **no difference** in any scenario |
| v2 is worse than transcript when a **correction** must be applied (C6) | **yes** (−0.38, secondary, Holm p = 0.016) |

The development results (v2 average 0.91 against transcript 0.62) did **not** carry over. They were tuned on
the development scenarios, whose vague rules (flagged, heavy) fit the belief format. The confirmatory
scenarios used marked and sealed rules, which do not.

## 2. Primary results (pre-registered; `analysis_v2.md`)

Final-round target accuracy on `HeldoutConfirm`. Test: two-sided permutation test, Holm over H1–H4.
Supported only if Holm p < 0.05, Δ ≥ 0.15 and the 95% bootstrap CI is above 0.

### Superiority, v2 vs transcript

| | scenario | n (v2/transcript) | v2 | transcript | Δ [95% CI] | p (Holm) | Cliff's δ | supported |
|---|---|---|---|---|---|---|---|---|
| H1 | C1 vague (marked) | 20/20 | 0.28 | 0.28 | +0.00 [−0.18, +0.18] | 1.000 | −0.09 | no |
| H2 | C2 vague (sealed) | 20/20 | 0.53 | 0.78 | −0.25 [−0.45, −0.05] | 0.094 | −0.36 | no (opposite direction) |
| H3 | C4 conflict (marked) | 20/20 | 0.93 | 0.57 | +0.37 [+0.23, +0.50] | 0.0001 | +0.66 | **yes** |
| H4 | C5 conflict (flagged) | 20/20 | 1.00 | 0.42 | +0.57 [+0.38, +0.78] | < 0.0001 | +0.65 | **yes** |

H2: the raw p is 0.047, but after Holm correction it is 0.094, so no difference is claimed. The point
estimate and the exploratory failure analysis (§5) both say transcript is better there.

### Non-inferiority, margin 0.10 (lower 95% CI bound of v2 − transcript must exceed −0.10)

| | scenario | n | v2 | transcript | Δ [95% CI] | result |
|---|---|---|---|---|---|---|
| N1 | C3 long history | 15/15 | 0.97 | 0.90 | +0.07 [+0.02, +0.11] | non-inferior |
| N2 | C7 all rules in query | 15/15 | 0.93 | 0.96 | −0.03 [−0.07, +0.01] | non-inferior |
| N3 | C8 irrelevant history | 15/15 | 0.97 | 0.87 | +0.10 [+0.01, +0.24] | non-inferior |
| N4 | C9 distractors only | 15/15 | 0.90 | 0.89 | +0.02 [−0.13, +0.13] | **not shown** |

N4 is **inconclusive, not evidence of harm**: the point estimate is flat, but the CI is wide (v2 sd 0.26)
because one of its 15 runs was a generation failure scoring 0. The pre-registered claim "non-inferior on all
four controls" therefore does **not** hold.

### Run integrity

* 400 pre-registered runs: 398 complete, 2 genuine generation failures scored 0 as pre-registered
  (C8 transcript run 8; C9 beliefdb-v2 run 12; invalid PDDL in all 3 attempts). No run excluded.
* 28 runs lost to the spend cap, a connection reset and two restarts were archived
  (`superseded_infrastructure/`) and re-run from scratch with the unchanged code (addendum, deviation 3).

## 3. Secondary results (not confirmatory)

| comparison | result |
|---|---|
| v2 vs v1, C1 / C2 / C4 / C5 / C3 | no planning difference (Δ −0.05, −0.02, +0.02, 0.00, +0.04; all Holm p = 1.0) |
| v2 vs transcript, C6 correction | v2 0.54 vs 0.92, Δ −0.38 [−0.54, −0.21], Holm p = 0.016: **transcript better** |
| pooled over C1, C2, C4, C5 | v2 − transcript = +0.17, p = 0.0025, driven entirely by C4 and C5 |

## 4. Belief quality (reported separately from planning)

BeliefDB conditions, scenarios with history, final round (`analysis_v2.md`):

| | v1 | **v2** |
|---|---|---|
| runs | 80 | 121 |
| **Precision** (shown beliefs that are true) | 0.911 | **0.984** (run-level Δ +0.030 [+0.004, +0.056], p = 0.021) |
| **Coverage, structured** (as an active belief) | 0.62 | 0.62 |
| **Coverage, any form** (also verbatim, conflict, clarification) | 0.62 | **1.00** |
| **Brier score** (lower is better) | 0.080 | **0.013** |
| **ECE** | 0.040 | **0.011** |
| Other-system statements kept out of the store | not filtered | 87 / 87 |
| Relevant statements wrongly excluded | — | 0 / 189 |

Reliability: v2 beliefs at confidence 0.9–1.0 were 99% correct (n = 188). The 0.8–0.9 bin held only 5
beliefs at confidence 0.86 and was 60% correct, too few to judge. v1's top bin claimed 0.95 and achieved 0.91.

So v2's belief store is clearly better: more accurate, calibrated, and nothing relevant is lost. That did not
translate into better planning accuracy except where contradictions matter.

## 5. Exploratory analysis (not pre-registered; `exploratory_v2.md`)

**Sensitivity arm: transcript with a belief-free "newest candidate wins" tie-break** (12 runs per scenario,
C1–C5; run after the freeze, addendum):

| scenario | v2 | transcript | transcript + newest-wins | Δ v2 − newest-wins [95% CI] |
|---|---|---|---|---|
| C1 vague (marked) | 0.28 | 0.28 | 0.39 | −0.11 [−0.38, +0.17] |
| C2 vague (sealed) | 0.53 | 0.78 | 0.54 | −0.02 [−0.26, +0.22] |
| C3 long history | 0.97 | 0.90 | 0.90 | +0.07 [+0.01, +0.12] (p = 0.044) |
| C4 conflict (marked) | 0.93 | 0.57 | 0.42 | **+0.52** [+0.29, +0.72] |
| C5 conflict (flagged) | 1.00 | 0.42 | 0.62 | **+0.38** [+0.17, +0.62] |

1. **The contradiction advantage is not a selection artefact.** Even against transcript with the tie-break
   fix, v2 is far ahead on C4 and C5.
2. **The selection fix does not explain much elsewhere.** On the confirmatory vague scenarios the stronger
   transcript is no better than v2. The development jump on D1 (0.08 → 0.92) did not appear on C1/C2.
3. **The mechanism works as designed.** Final models from round 2 or later: v2 67 of 151 runs, transcript
   8 of 151, v1 4 of 96, newest-wins transcript 60 of 60. The belief-consistency score changed the first
   parent in 116 of 411 tied rounds. It moved the models without making them better on the vague scenarios.

**Where v2 fails.** Most-failed held-out problems (final round, all scenarios): v2 fails **H-sealed-2** 42
times and **H-marked-2** 38 times; transcript fails H-marked-1 and H-marked-3 30 times each, H-marked-2 36
and H-sealed-2 only 21. Within the vague and correction scenarios:

| scenario | problem | transcript | v1 | v2 |
|---|---|---|---|---|
| C2 vague (sealed) | H-sealed-2 | 1/20 fail | 5/12 | **12/20** |
| C6 correction (sealed) | H-sealed-2 | 0/12 | 8/12 | **10/12** |
| C1 vague (marked) | H-marked-2 | 7/20 | 0/12 | **15/20** |

H-sealed-2 and H-marked-2 are the problems where a rule must **not** apply to a particular object (a sealed
block may have things stacked on it; a marked block may itself be stacked). BeliefDB models tend to
over-apply the rule. **Hypothesis (untested):** a belief like "stack forbids sealed" does not say whether
the sealed object is the one being moved or the one being stacked onto. The vague question I wrote
("must NOT be done when a 'sealed' object is involved") inherits that ambiguity. Transcript keeps the user's
exact wording and avoids it. This is consistent with the failure pattern but has not been tested directly.

**Dialogue (v2):** 60 vague questions asked and answered; 138 verification questions answered yes 130,
no 8, unsure 0.

**Cost per run:** BeliefDB conditions made about 10 Gemini calls (v1 9.6, v2 10.6) against 3.4 for transcript,
at similar wall-clock time (about 365 s against 309 s).

## 6. What worked, what did not

**Worked:** conflict handling (confirmed twice, in the v1 study and now for v2), belief precision and
calibration, scope filtering of other-system statements (87/87, no relevant statement dropped), the
verification dialogue (it caught the few wrong beliefs), and `SELECT` as a mechanism.

**Did not work:**
* v2's planning accuracy on vague statements and corrections.
* The development-to-confirmation transfer: the tuned gains were overfit to scenarios whose rules suited
  the belief format.
* v2 added no planning accuracy over v1 in any scenario.

## 7. Limitations

* **One synthetic domain**, four hidden rules, and a simulated user who always answers correctly. The v1
  noisy-user scenario was not repeated for v2.
* **Representation:** triples cannot express which action parameter a rule constrains, or rules over two
  predicates. This is the leading explanation for v2's losses and is not yet tested.
* **SELECT** also fixes a pipeline cap that limits transcript memory. The pre-registered comparison is
  system against system as built; the exploratory arm separates the effects but is not confirmatory.
* **N4 inconclusive**, and the generation failures (2 of 400) hit a small number of cells.
* **Interruptions:** the run was resumed twice (spend cap, restart). All affected runs were re-run from
  scratch under the unchanged frozen code; the procedure is logged and verified (all frozen hashes unchanged).
* **Development ablations** (`dev-v2-ablations`) did not run, so the individual contribution of each of the
  seven switches is not measured.
* **One unplanned interim look** (descriptive means shown on request at 330 of 400 runs, no decisions
  changed; addendum).

## 8. Best configuration supported by the evidence

* **Confirmed:** BeliefDB (v1 or v2) for contradiction handling. v2's belief quality is better than v1's.
* **Not supported:** claiming v2 is generally better than transcript, or better than v1 for planning.
* **Practical recommendation:** use BeliefDB's contradiction tracking, verification and scope filtering
  *together with* the user's exact wording shown to the generator, which the HYBRID switch already does
  for statements it cannot structure. Do **not** rely on the vague-statement question for rules that
  apply to one object of an action until its wording is fixed. This recommendation is a hypothesis, not a
  tested configuration.

## 9. Independent verification (`verification_v2/verification.md`)

14 of 15 checks pass:
* 5,174 independent planner re-runs of the final models: 0 verdict disagreements, 0 score differences.
* Truth re-derived and matched.
* No held-out or true-model text in any prompt input or attempt log.
* 16 selection problems everywhere.
* Each condition received only its own memory; v2 behaviour only in v2 runs.
* 73 frozen files unchanged.
* The primary statistics were recomputed with a different seed and a Mann-Whitney test as sensitivity check,
  and the decisions are identical.

The one non-pass, `all_complete`, is expected: it counts the 2 generation failures, which the
pre-registration scores 0.

## 10. Reproduction

```bash
export BELIEFDB_BASE_URL=http://localhost:8081      # experiment BeliefDB instance, frozen jar
# the run (resumable; never use memory_experiment.py to resume)
.venv/bin/python experiments/resume_confirm_v2.py confirm-v2-20261026 --workers 8
.venv/bin/python experiments/analysis_v2.py        confirm-v2-20261026    # analysis_v2.md / .json
.venv/bin/python experiments/verify_v2.py          confirm-v2-20261026    # verification_v2/
.venv/bin/python experiments/explore_v2.py confirm-v2-20261026 --exploratory confirm-v2-20261026-exploratory
.venv/bin/python experiments/dev_report_v2.py                              # development report
.venv/bin/python -m pytest tests -q                                        # 84 tests
```

| what | where |
|---|---|
| per-run results | `experiments/results/confirm-v2-20261026/<scenario>/<condition>/run<N>.json` (+ `.audit.json`) |
| pre-registered analysis | `experiments/results/confirm-v2-20261026/analysis_v2.md`, `.json` |
| independent verification | `experiments/results/confirm-v2-20261026/verification_v2/` |
| exploratory | `experiments/results/confirm-v2-20261026/exploratory_v2.md`, `…-exploratory/` |
| archived infrastructure failures | `experiments/results/confirm-v2-20261026/superseded_infrastructure/` |
| development evidence (exploratory) | `experiments/results/dev_v2_report.md`, `dev-v2-{main,select,tiebreak}/` |
| pre-registration, addendum, freeze | `experiments/v2_preregistration.{md,json}`, `v2_preregistration_addendum.md`, `v2_freeze_manifest.json` |
| v1 confirmatory study (unchanged) | `experiments/results/confirm-20261025/` |
| generated models, prompts, dialogues | `experiments/workspaces/confirm-v2-20261026/<run>/` |
