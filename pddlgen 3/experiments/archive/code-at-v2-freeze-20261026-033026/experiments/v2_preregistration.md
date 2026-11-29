# Pre-registration: BeliefDB v2 confirmatory experiment (`v2-prereg-20261026`)

Written on 2026-10-26, before any run on the confirmatory spec or the `HeldoutConfirm/` problems.
The machine-readable version, `experiments/v2_preregistration.json`, is what `experiments/analysis_v2.py`
and `experiments/verify_v2.py` read. Both files, all pipeline code, the BeliefDB jar, the specs, the
calibration table and every problem file are pinned in `experiments/v2_freeze_manifest.json`.

## 1. Question

Does BeliefDB v2 give better downstream planning accuracy than plain transcript memory when relevant
facts were stated in earlier sessions? Does it do so without losing accuracy where transcript memory is
already sufficient? And are its beliefs more precise and better calibrated than v1's?

## 2. What was developed, and on what data

All development used `memory_scenarios_v2_dev.json` (D1–D6) and `HeldoutDev/`. Development results:
`experiments/results/dev-v2-main`, `dev-v2-select`, `dev-v2-tiebreak`. The confirmatory spec
(`memory_scenarios_v2_confirm.json`, C1–C9) was written before the development runs. It uses new
statement wordings, new other-system distractors and a fresh held-out set (`HeldoutConfirm/`,
planner-verified). Nothing from it has been run.

Frozen v2 configuration (condition `beliefdb-v2`): HYBRID, SCOPE, VAGUE, VERIFY, REVISION, CALIBRATE and
SELECT, all on. The calibration table (`belief_calibration_v2.json`) was fit on the development v2 runs
only: in_scope 0.853 (98/114 true), unclear 0.60 (default, no dev data), verified/clarified 0.99
(182/182 true). SELECT was added after development showed that, in all conditions, parent selection
discarded new candidates that tied with preserved parents. So nothing learned after round 1 reached the
final model. On dev, D1 went from 0.08 to 0.92 with SELECT (6 runs each).

## 3. Conditions

* `transcript`: the earlier-session statements verbatim in the prompt (dated, oldest first). Unchanged
  from the v1 study.
* `beliefdb`: BeliefDB v1 (all v2 switches off; identical to the code behind confirm-20261025).
* `beliefdb-v2`: the frozen v2 configuration above.

All conditions use the same generator model (Gemini via Vertex AI), the same 16 selection problems, 3
rounds, and the same deterministic simulated user. Each run has a fresh workspace and BeliefDB entity.

## 4. Outcomes

* **Primary:** final-round (round 3) accuracy on the scenario's target problems in `HeldoutConfirm/`.
* **Scoring:** a completed run scores its final round. A generation failure (no valid candidate batch
  after all attempts) scores 0. A run lost to a network or infrastructure failure, after the runner's
  automatic retries, is excluded and reported.
* **Also reported, not tested:** control-problem accuracy and accuracy on all 13 held-out problems.
* **Belief quality** (BeliefDB conditions; scenarios C1–C6 and C9; final round; `belief_metrics.py`),
  reported separately from planning:
  * belief precision;
  * coverage, structured and any-form;
  * Brier score and ECE, with the reliability table;
  * scope decisions.

## 5. Hypotheses and tests

### Primary family: superiority, `beliefdb-v2` vs `transcript`

| id | scenario | expectation |
|---|---|---|
| H1 | C1-vague-marked | v2 > transcript |
| H2 | C2-vague-sealed | v2 > transcript |
| H3 | C4-conflict-marked | v2 > transcript |
| H4 | C5-conflict-flagged | v2 > transcript |

Test: a two-sided Monte-Carlo permutation test on the difference in means, unpaired. Holm adjustment over
H1–H4. A hypothesis is **supported** only if all three hold:
* the Holm-adjusted p is below 0.05;
* the difference is at least 0.15;
* the 95% bootstrap CI of the difference lies above 0.

Otherwise it is reported as not supported. A significant difference in the opposite direction is
reported as such.

### Primary family: non-inferiority, `beliefdb-v2` vs `transcript`, margin 0.10

| id | scenario |
|---|---|
| N1 | C3-long-history |
| N2 | C7-all-in-query |
| N3 | C8-irrelevant-history |
| N4 | C9-distractors-only |

A scenario counts as non-inferior if the lower bound of the 95% bootstrap CI of (v2 − transcript) is
above −0.10. Each scenario is a separate claim. The claim "non-inferior on all controls" requires all four
(intersection–union; no adjustment).

### Secondary (Holm within the family; reported as secondary evidence only)

* S1–S5: v2 vs v1 on C1, C2, C4, C5 and C3. Expected direction v2 ≥ v1; tested two-sided.
* S6: v2 vs transcript on C6-correction, two-sided.
* Pooled, scenario-stratified permutation test of v2 − transcript over C1, C2, C4 and C5.
* Belief quality, v2 vs v1:
  * run-level precision difference (bootstrap CI, permutation p);
  * coverage, Brier and ECE, descriptive.
  * Expected: v2 precision ≥ v1, v2 ECE ≤ v1, v2 any-form coverage ≥ v1.

## 6. Sample size

From development variance (`experiments/power_v2.py`, `v2_power_plan.json`). Six-run dev cells understate
variance, so the sizes exceed the simulated minimum.

| cells | transcript | beliefdb-v2 | beliefdb (v1) |
|---|---|---|---|
| C1, C2, C4, C5 | 20 | 20 | 12 |
| C3 | 15 | 15 | 12 |
| C7, C8, C9 | 15 | 15 | 8 |
| C6 | 12 | 12 | 12 |

That is 400 runs × 3 rounds. The simulated power at these sizes was about 1.0 for the conflict analogue,
the vague-flagged analogue and every non-inferiority test. It was near 0 for the vague-heavy analogue,
where transcript already scored 0.67 on dev. So H1 and H2 are genuinely uncertain.

## 7. Procedure and integrity rules

* The run is executed once:
  `memory_experiment.py --spec experiments/memory_scenarios_v2_confirm.json --conditions transcript,beliefdb,beliefdb-v2 --runs 20 --runs-override <per-cell counts> --rounds 3`
  Jobs are interleaved by run index, so API drift affects all conditions alike.
* No code, configuration, prompt, calibration, spec or problem file changes after the freeze. Any
  deviation is reported.
* No interim looks are used for decisions. The runner writes a progress report after each run; it is not
  used to stop, extend or alter the experiment.
* If the run cannot finish in the available time:
  * the incomplete cells are reported as incomplete, with their counts;
  * hypotheses whose cells did not reach the registered n are reported as **not confirmed** (insufficient
    data);
  * the remaining runs can be completed later with the same command, since the runner is resumable.
* Independent verification, `experiments/verify_v2.py`, covers: inventory, truth re-derivation, score
  recomputation from raw verdicts and from the final models' PDDL, leakage scans, the condition
  information check, v2-only behaviour, frozen hashes, and recomputed statistics.
* Exploratory analyses (mechanisms, ablations, failure analysis) are labelled as such and are not used as
  confirmatory evidence. The development ablations and tie-break controls (`dev-v2-tiebreak`,
  `dev-v2-ablations`) use development data only. They may finish after the freeze; they cannot change
  the frozen configuration.
