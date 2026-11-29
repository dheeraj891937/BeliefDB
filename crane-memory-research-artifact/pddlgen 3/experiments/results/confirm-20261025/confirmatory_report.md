# BeliefDB vs. transcript memory — confirmatory report (verified)

Experiment `confirm-20261025` · pre-registered 2026-10-25 before any confirmatory run
(`experiments/confirmatory_preregistration.md`, sha256 `ef8ad838…504951c`) · **independently verified** (see §4).

## 1. Conclusion
**Neither approach is better overall; the evidence is scenario-dependent and each side has a confirmed win.**

| scenario | tests | winner (pre-registered rule) | Δ BeliefDB − transcript [95% CI] | p (Holm) |
|---|---|---|---|---|
| **S6** contradicting statements *(primary, H1)* | conflict handling | **BeliefDB** | **+0.26** [+0.12, +0.38] | 0.0009 |
| **S12** long history, look-alike distractors *(H2)* | relevance filtering | **transcript** | **−0.16** [−0.24, −0.08] | 0.0010 |
| **S9** vague history *(H3)* | imprecise statements | **transcript** | **−0.33** [−0.50, −0.17] | 0.0017 |

BeliefDB's structure helps when the history **contradicts itself and recency misleads**; it hurts when the history is **long and contains
look-alike statements about something else**, or **vague**. A scenario-aware pooled test (exploratory) shows no overall difference
(Δ = −0.04, p = 0.38). This does **not** show BeliefDB is generally better than keeping the conversation history.

## 2. Results (confirmatory; final-round held-out target accuracy per run)
| H | scenario | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ [95% CI] | Cliff's δ [95% CI] | p (perm.) | p (Holm) | perfect runs B / T | decision |
|---|---|---|---|---|---|---|---|---|---|
| H1 | S6 | 0.92 ± 0.19 (25) | 0.66 ± 0.28 (25) | +0.26 [+0.12, +0.38] | +0.49 [+0.25, +0.72] | 0.0009 | 0.0009 | 84% / 36% | **BeliefDB wins** |
| H2 | S12 | 0.76 ± 0.18 (25) | 0.92 ± 0.10 (25) | −0.16 [−0.24, −0.08] | −0.53 [−0.76, −0.26] | 0.0005 | 0.0010 | 20% / 56% | **transcript wins** |
| H3 | S9 | 0.03 ± 0.13 (15) | 0.37 ± 0.30 (15) | −0.33 [−0.50, −0.17] | −0.60 [−0.87, −0.33] | 0.0017 | 0.0017 | 0% / 7% | **transcript wins** |

- **Test and design:** unpaired two-sided permutation test on the difference in means (100,000 permutations, seed 20261025), bootstrap 95% CIs (20,000), Holm
  correction over H2/H3, decision rule *p < 0.05 and |Δ| ≥ 0.15 and CI excludes 0*. Runs of the two conditions share no workspace, BeliefDB entity or random
  state (verified), so the unpaired test is the correct design; run index is not a pairing. (The earlier `benefit-full` report called its comparison "paired by run index";
  that was a misnomer, and its per-scenario p-values should not be cited.)
- **Sample size:** 25 / 25 / 15 runs per condition from the pilot-based power analysis (`confirmatory_power.py`: assurance 0.84 / 0.84 / 0.83); 130 runs, 390 rounds. Observed effects matched the pilot's.
- **Multiplicity:** H1 is alone at α = 0.05; H2/H3 Holm-corrected; all three also survive a Bonferroni correction over the three hypotheses.
- **Robustness (independent recomputation, different seeds):** same decisions; permutation p = 0.0011 / 0.0005 / 0.0015; Mann-Whitney p = 0.0006 / 0.0008 / 0.0008;
  3-round-mean outcome p = 0.0001 / 0.0001 / 0.0007. Exploratory sensitivity analysis over **all 13 held-out problems** (targets + controls) keeps all directions and
  significance (S6 +0.037, S12 −0.086, S9 −0.051; all p < 0.02, uncorrected) with smaller magnitudes because controls dilute the effect.
  Final-round control accuracy is similar across conditions (S6 0.97/0.97, S12 0.99/1.00, S9 1.00/1.00).
- **Cost:** BeliefDB 1.5–1.6 Gemini calls/round vs 1.0–1.2; 2–16 extra calls per run to ingest the history (S6 4, S9 2, S12 16);
  11–15 s/round slower in S9 and S12 (S6: 82 s vs 87 s; latency not tested statistically).

## 3. Why — mechanism diagnosis (exploratory, post-hoc; details in `verification/mechanism_diagnosis.md`)
A static reading of each final model's PDDL (which hidden rule it implements, on which object) predicts the held-out target score in **50/50** S6 runs.
- **S6 (BeliefDB wins).** *Evidence:* in all 25 BeliefDB runs both statements were extracted correctly, the contradiction became an open conflict, a question was asked and the
  simulated user answered truthfully; 21/25 final models implement the sealed rule correctly vs 6/25 (transcript), where 14/25 models have no stacking restriction.
  The 4 imperfect BeliefDB runs failed *after* a correct belief reached the prompt (generation side). *Interpretation (untested):* raw history lets Gemini treat the later statement as
  superseding; BeliefDB lets the user decide.
- **S12 (transcript wins).** *Evidence:* a statement about *another system* ("in the warehouse simulator … marked pallets could never be picked up") was extracted as
  `pick-up forbids marked` in 25/25 runs and passed the predicate-only relevance filter into the round-1 prompt in 25/25 (the sentence, scope included, was quoted beneath it).
  14/25 BeliefDB final models forbid lifting marked blocks (transcript 2/25), and all 14 fail H-marked-2 (14/14 vs 0/11, Fisher p < 0.0001). The distractor survives because BeliefDB asks only when the model
  *disagrees* with a user belief: in 12 runs the model adopted it, so no question arose; in 2 runs the user's correct answer was stored as CONFLICTING and the distractor stayed active; in the 11 runs where
  the model disagreed, the question archived the distractor and the model stayed correct (11/11). **This explains only 10 of the 28 excess failures**; the gap without that problem is still −0.12.
  The other 18 (5 runs lacking several rules although the beliefs were in the prompt; all five hit the 3-question cap in round 2) are **unexplained**.
  Extraction naming and supersession of the flagged-table correction were consistent in 25/25 runs, so those are ruled out.
- **S9 (transcript wins).** *Evidence:* the vague statement yielded **no claim** in 15/15 runs; no round-1 prompt mentioned flagged tables; BeliefDB asked no question about them.
  Models restricting put-down on flagged tables: transcript 8/15 vs BeliefDB 1/15 (Fisher p = 0.014) — the sentence itself nudged Gemini to guess. BeliefDB equals the pilot's no-memory baseline (0.00, n = 5).
  BeliefDB asks about contradictions, never about missing or vague information.

## 4. Verification of the reported findings (`verification/verification.md`, `verification.json`)
Independent script (`experiments/verify_confirmatory.py`), sharing no code with the original analysis. **All checks pass**:
- 130 runs, 25/25/15 per condition, all complete, 3 rounds each, 130 distinct workspaces/entities, no recorded infrastructure errors, **0 invalid models / planner errors** on the held-out set, 0 generation failures, 0 excluded runs.
- Expected held-out verdicts **re-derived by running Fast Downward on the true model** = recorded truth. Every score recomputed from the raw held-out verdicts (0 discrepancies).
- **All 130 final selected models re-evaluated from their PDDL files on the 13 held-out problems (1,690 planner runs): 0 disagreements** with the recorded verdicts.
- Protocol: no `Heldout/` folder in any workspace; no held-out problem name or true-model text in any prompt input or generation log; exactly 16 selection problems per round; the transcript condition received the full history and no BeliefDB context, the BeliefDB condition BeliefDB context and no raw history, every round (no round without BeliefDB context); all 14 pinned code/spec/build files unchanged (re-checked after each reboot).
- Statistics recomputed independently: means, effect sizes, Cliff's δ and decisions identical; p-values agree within Monte-Carlo error.
- Two unclean reboots interrupted the run (20:58 and 22:40). Completed runs were kept, interrupted runs rerun from scratch on fresh entities per the pre-registered rule. The first reboot **emptied round-3 log files of two runs** (S6 BeliefDB run 1, S6 transcript run 2) and one audit file; for the two runs the round-3 model selection was recomputed from their PDDL files (8 models × 16 problems) and matches the record (P2, 16/16); the audit file was regenerated from BeliefDB's stored beliefs and marked as such.
- The verification script's first run produced two false alarms, both bugs in the script itself (a non-PDDL file in `Testcase/` counted as a problem; the true model's domain name not aligned to the selection problems); fixed and recorded here.

## 5. Limitations
- One domain, one model (gemini-3.6-flash); scenarios written by the experimenters; S6 is built so that recency is misleading — how common that is in real histories is unknown.
- The simulated user is always right; the pilot's noisy-user scenario (S10) suggested wrong answers can be locked in as "confirmed". The mechanism of the S6 win (conflict flagging vs. the question vs. quoted wording) was not isolated confirmatively.
- Target-only scoring can be met through an alternative rule (3 S6 transcript runs); controls catch these (0.75 control accuracy) and the all-13 sensitivity analysis agrees.
- The S9/S12 weaknesses were diagnosed after seeing pilot data and deliberately left unfixed. Mechanism claims are correlational, within a randomised comparison of conditions.
- About 15–20 network failures were observed during monitoring but retry counts were not logged centrally (only the final attempt of each run is stored); all recovered within the 4 attempts.

## 6. Code changes, and unresolved issues
**Code changes (this verification pass):** added `experiments/verify_confirmatory.py`, `experiments/diagnose_mechanisms.py`, `verification/manifest.json`; regenerated one emptied audit file. **No experiment code, scenario, problem or earlier result was changed or rerun** (no API cost; ≈ 2,000 planner runs for verification).
Earlier in the session (before the confirmatory run, pre-registered): BeliefDB `GroundingService` fix for the HTTP 500 (lazy beliefs read outside a transaction), PDDLGen records BeliefDB failures as infrastructure errors, `--runs-override`, `confirmatory_*` scripts.

**Unresolved:**
1. BeliefDB asks only about model-vs-user disagreements, so a distractor adopted by the model is invisible to it (12/25 S12 runs).
2. Confirming a belief that contradicts an active one can leave the confirmed belief CONFLICTING (2/25 S12 runs); the revision is a weighted tie, not "the user said so".
3. The relevance filter is predicate-only; a structured belief extracted from another system's statement is presented as a user belief about this domain.
4. Vague statements yield no belief and no question (S9).
5. 18 of the 28 excess S12 failures unexplained; the question cap (3/round) may crowd out useful questions — untested.
6. Per-attempt retry counts are not logged.

## 7. Commands, runtime and files
```bash
cd "pddlgen 3"
.venv/bin/python experiments/confirmatory_power.py                                   # 47 s
BELIEFDB_BASE_URL=http://localhost:8081 systemd-inhibit --what=sleep:idle \
  .venv/bin/python memory_experiment.py --scenarios S6-conflicting-timestamps,S12-long-history,S9-ambiguous-history \
  --conditions transcript,beliefdb --runs 25 --runs-override S9-ambiguous-history=15 --rounds 3 \
  --workers 8 --experiment-id confirm-20261025            # 20:53–22:48 incl. two reboots; resumed twice, completed runs skipped
.venv/bin/python experiments/confirmatory_analysis.py --experiment-id confirm-20261025 --label confirmatory
.venv/bin/python -W ignore experiments/verify_confirmatory.py --experiment-id confirm-20261025        # 1.5 min, 1,690+ planner runs
.venv/bin/python -W ignore experiments/diagnose_mechanisms.py --experiment-id confirm-20261025
```
Experiment: ≈ 1 h 55 min wall clock for 130 runs / 390 rounds / 512 round-time Gemini calls on 8 worker processes (≈ 10 h sequentially).
Files in `experiments/results/confirm-20261025/`: `confirmatory_report.md` (this), `confirmatory_analysis.md/json` (original pre-registered analysis, unchanged),
`verification/` (`verification.md/json`, `mechanism_diagnosis.md`, `mechanism_data.md/json`, `manifest.json` with SHA-256 of every raw result, problem file, script, the BeliefDB build and the commands),
`<scenario>/<condition>/run<N>.json` + `.audit.json` (raw per-round data and audit chains), `logs/`, `experiment_config.json`, `launch.txt`.
Workspaces with prompts, candidates and planner logs: `experiments/workspaces/confirm-20261025/`.
