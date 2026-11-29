# Why BeliefDB wins on S6 and loses on S12 / S9 — mechanism diagnosis

**Status: exploratory, post-hoc.** Not pre-registered; made after seeing the confirmatory results. All numbers come from
`mechanism_data.md/json` (computed by `experiments/diagnose_mechanisms.py` from the raw runs, the selected models' PDDL and BeliefDB's
stored beliefs). "Evidence" = measured; "Interpretation" = my reading, **not tested** unless stated.

How the diagnosis works: for each run, the final selected model's PDDL is parsed to see which hidden rule it actually implements and on
which object. This static reading **predicts the held-out target score in 50 of 50 S6 runs**, so it is a valid lens (first version of
the classifier mislabelled 6 runs; it was refined for over-restriction and for an alternative encoding — see `mechanism_data.md` §B).

## Summary

| scenario | BeliefDB − transcript | what the evidence shows | confidence |
|---|---|---|---|
| **S6** (win) | +0.26 | BeliefDB's pipeline worked identically in 25/25 runs (both statements extracted, conflict detected, question asked, oracle answer true); 21/25 final models implement the rule correctly vs 6/25 for the transcript | high (measured) |
| **S12** (loss) | −0.16 | A look-alike statement about *another system* was turned into a belief about *this* domain and adopted; it explains **10 of 28** excess failures. The rest (18) is **unexplained** | high for the 10, none for the 18 |
| **S9** (loss) | −0.33 | The vague sentence produced **no belief** in 15/15 runs, so BeliefDB's prompt had nothing about flagged tables; BeliefDB ≈ no-memory baseline | high (measured) |

## S6 — contradicting statements (BeliefDB wins)

**Evidence**
- All 25 BeliefDB runs are identical up to the generator: the earlier (true) statement became `stack forbids sealed`, the later (false) one
  `stack does_not_forbid sealed`, neither flagged as a correction; BeliefDB kept them as an open conflict; it asked the user which holds;
  the answer was truthful (25/25) and the false statement was archived.
- Final model's sealed rule: BeliefDB correct 21, over-restricted (also forbids stacking onto a sealed block) 2, missing 2.
  Transcript correct 6, missing 14, over-restricted 1, wrong block 1, alternative encoding 3.
- In the 14 transcript runs with no stacking restriction the later statement ("sealed blocks can be stacked") is the one a model that
  ignored the earlier rule would follow.
- The 4 imperfect BeliefDB runs occur **after** a correct belief reached the prompt: failures there are on the generation side
  (2 ignored the rule, 2 over-applied it).

**Interpretation (not tested):** the transcript condition fails because Gemini often treats the later statement as superseding; BeliefDB
avoids this because the contradiction is surfaced and resolved by the user rather than by recency. The earlier 5-run ablation (exploratory, n = 5)
pointed the same way (no correction handling → 40%, no clarification → 70%) but the confirmatory run did not isolate which component matters.

**Caveats:** S6 is built so that "the latest statement wins" is wrong, and the simulated user is always right.

## S12 — long history with look-alike distractors (BeliefDB loses)

**Evidence**
- *Extraction was faithful, not the problem.* The distractor "in the warehouse simulator … marked pallets could never be picked up"
  became `pick-up forbids marked` in 25/25 runs; the other two distractors became claims on activities that are not part of the true domain
  (`load`, `unload`) or contradicted the true sealed rule (and were resolved by a clarification question in 25/25 runs; that belief never reached the prompt). The extractor used the same activity names for the outdated statement and
  its correction in all 25 runs, and the correction superseded it in all 25.
- *The relevance filter keeps it in.* The filter checks predicate names only; "marked" is a domain predicate, so the claim reached the
  round-1 prompt in 25/25 runs. Note the prompt **did** show the scope: the user's sentence ("In the warehouse simulator we built last month,
  marked pallets …") was quoted directly beneath the belief line. (I had suspected that extraction stripped the scope; that is **not** what happened.)
- *The model adopted it.* Final models forbidding the lifting of marked blocks: BeliefDB 14/25 (round 1: 14, round 2: 17, round 3: 14) vs
  transcript 2/25. Every one of these fails H-marked-2 (move a marked block): 14/14 vs 0/11 (Fisher p < 0.0001).
- *Why it persists despite clarification.* End-of-run belief state vs final model (queried from BeliefDB):
  | distractor belief state | final model forbids lifting marked blocks | runs |
  |---|---|---|
  | active, never questioned | yes | 12 |
  | active; the user's true answer stored as CONFLICTING | yes | 2 |
  | archived; true belief confirmed | no | 11 |
  BeliefDB only asks when the **model disagrees with a user belief**. When the generator adopted the distractor, model and belief agreed,
  so no divergence arose and no question was asked (12 runs). In 2 runs a question was answered correctly, but the confirmed belief was
  stored as CONFLICTING (a weighted-revision tie) and the distractor stayed active.
- The distractor explains only part of the deficit: failed target problems (run × problem) are 14 (transcript) vs 42 (BeliefDB); H-marked-2 accounts for
  **10** of the excess 28. The gap without that problem is **−0.12** (vs −0.16 with it).
- Extraction and supersession succeeded for the flagged-table correction in 25/25 runs, yet 5 BeliefDB final models do not restrict picking up from flagged
  tables (transcript: 1). Five BeliefDB runs (5, 8, 12, 17, 20) lack several rules at once although the relevant beliefs were in their round-1 prompts.
  In round 1 these runs were asked only 1 question; in round 2 **all five hit the 3-question cap** (runs 8 and 20 again in round 3),
  so questions about other divergences may have crowded out useful ones — this was **not analysed**.
  **The cause of these 18 excess failures is not identified.**

**Interpretation (not tested):** the structured belief line ("the user's belief about this domain, confidence 0.95") may be read as a stronger
statement about *this* domain than the same sentence inside a dated transcript. A denser prompt (7 statement groups plus open-conflict and
divergence sections) may also dilute attention to some rules. Neither was tested.

## S9 — vague history (BeliefDB loses)

**Evidence**
- The vague sentence ("be careful with flagged tables, there are some restrictions on using them") produced **no claim** in 15/15 runs; no
  S9 round-1 prompt mentioned flagged tables; 3 clarification questions were asked in 45 rounds (two about table-full, one about heavy-capable; none about flagged tables).
- Final models restricting put-down on flagged tables: transcript 8/15, BeliefDB 1/15 (Fisher p = 0.014). The conditions differ only in whether
  the sentence reaches the prompt, so the sentence itself nudged Gemini to guess a put-down restriction; BeliefDB's prompt never had it.
- BeliefDB's mean (0.03) equals the pilot's no-memory baseline for S9 (0.00, n = 5, separate experiment).

**Interpretation:** BeliefDB cannot represent an imprecise statement as a belief, and it asks questions only about contradictions,
never about missing or vague information, so it neither uses nor clarifies the statement. The transcript gains only a partial (put-down) hint,
never the full rule (one run of 15 perfect).

## Threats to the diagnosis and to the confirmatory outcome
- **Alternative encodings can earn target credit.** 3 S6 transcript runs passed both sealed target tests by requiring a heavy-capable crane to lift sealed blocks.
  Their control accuracy is 0.75, i.e. the controls catch them. Exploratory sensitivity analysis using **all 13 held-out problems** gives the same
  conclusions (S6 +0.037, p = 0.019; S12 −0.086, p = 0.0006; S9 −0.051, p = 0.019; no multiplicity correction), with smaller magnitudes because
  controls dilute the effect. Final-round control accuracy is similar across conditions (S6 0.97/0.97, S12 0.99/1.00, S9 1.00/1.00).
- Static PDDL analysis reads rules from preconditions only; semantically equivalent encodings elsewhere would be missed (the 50/50 prediction check
  bounds this for sealed in S6, not for the S12/S9 rules).
- Claims about *why* a model did or did not implement a rule are correlational (observational within a randomised comparison of conditions).
