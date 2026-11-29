# Future work: context for the next iteration of BeliefDB

Written 2026-10-31, after the v2 confirmatory run. Nothing in this file is implemented or tested. Evidence and
reproduction details: `experiments/v2_final_report.md`.

## 1. Where we stand (what the next person needs to know)

**Confirmed (pre-registered, independently verified):**
* BeliefDB (v1 and v2) beats transcript memory when earlier statements **contradict each other**
  (v2 vs transcript: C4 +0.37, C5 +0.57). It also holds against a transcript given the same selection fix.
* v2's beliefs are more accurate and better calibrated than v1's (precision 0.911 → 0.984, Brier 0.080 → 0.013;
  87/87 other-system statements excluded, 0/189 relevant statements wrongly dropped).
* v2 stays non-inferior to transcript on 3 of 4 simple controls (the fourth is inconclusive).

**Not confirmed / negative:**
* v2 does **not** beat transcript on vague statements (C1 equal, C2 −0.25, not significant after Holm).
* v2 is clearly worse on the correction scenario (C6, 0.54 vs 0.92).
* v2 plans no better than v1 in any scenario, despite far better beliefs.
* The development gains (v2 mean 0.91 vs transcript 0.62) did **not** transfer to fresh scenarios.

**Leading explanation (untested):** v2's losses concentrate in held-out problems where a rule must *not* apply
to a particular object (H-sealed-2: v2 fails 12/20 vs transcript 1/20 on C2; H-marked-2: 15/20 vs 7/20 on C1).
A belief triple `(activity, relation, predicate)` cannot say *which parameter* of an action is constrained,
and the vague-statement question ("must NOT be done when a 'sealed' object is involved") inherits that
ambiguity. Transcript keeps the user's exact wording and avoids it.

**Loose ends from this round:**
* The per-switch ablations (`dev-v2-ablations`) never ran, so each of the seven switches' contribution is unmeasured.
* `SELECT` amplifies whatever beliefs it is given. It is only safe with high-precision beliefs.
* v1 is left unmodified; v2 changes are all behind switches in `config.py`.

## 2. Ranked directions

Ranked by expected benefit against cost and risk.

### A. Test the parameter-role explanation (highest value, low cost)
*Question:* is the object-specific failure caused by the ambiguous vague question and belief format?
* **A1. Reword the vague question** to name the role: "the block being moved" vs "the block being stacked
  onto". Cheap: a prompt/option change in `belief_v2.build_vague_question`.
* **A2. Role-aware beliefs:** extend the triple with a parameter role, e.g. `stack forbids sealed@held`,
  `stack forbids marked@target`. Needs changes in the extractor prompt, `relation_registry` (PDDL → claims must
  say which parameter a precondition constrains), the BeliefDB schema (a `role` column) and SELECT scoring.
  Higher cost, directly addresses the diagnosed gap, and would also sharpen SELECT.
* **Success criterion:** on a fresh sealed/marked scenario set, v2 reaches transcript-level accuracy on the
  "must not apply" problems (H-sealed-2, H-marked-2) without losing the contradiction advantage.

### B. Hybrid memory: BeliefDB for structure, plus the full dated transcript
The results suggest the two methods fail in opposite places: BeliefDB wins on contradictions, transcript wins
when the exact wording of a rule matters. BeliefDB already shows the user's quote next to each belief
(`prompt.SHOW_STATEMENT_QUOTES`, on in the main conditions), and HYBRID passes statements it cannot structure.
What it does *not* show is the whole dated history, including statements the extractor turned into a
different claim than the user meant. Test a new condition that gives the generator the structured beliefs
**and** the complete raw transcript, against both parents.
* **Success criterion:** non-inferior to transcript on every scenario *and* superior on contradictions.
* **Risk:** it may re-import transcript's weakness on contradictions (recency bias), since the generator
  sees the misleading later statement again. The structured section would need to flag conflicts explicitly.

### C. Fix the corrections problem
C6 (a later "correction" of an earlier rule) was the worst v2 result (−0.38). Check whether the correction is
being extracted with the right polarity and parameter, and whether CORRECTION_GATED revision supersedes the
right belief. Start with a diagnosis of the 12 v2 C6 runs (`run<N>.audit.json` and `LOGS/dialogue.json`)
before changing anything.

### D. Make selection trustworthy
`SELECT` only changes ties, but it trusts every active belief.
* Weight beliefs by *verification state* (verified > unverified), not only by confidence.
* Add an agreement-with-evidence check: ignore a belief that no model can satisfy together with the rest.
* Explore a transcript-side analogue (an LLM judge that checks candidates against the transcript) so that
  memory methods are compared with equally strong selection.
* Consider selection problems that *do* depend on the rules for a held-aside "probe" set, so selection can use
  behaviour instead of claims.

### E. Run the missing ablations
Resume `dev-v2-ablations` (command in `v2_final_report.md` history; override list in
`experiments/dev_v2_ablations_override.txt`) on development scenarios to measure each switch's contribution.
Do this *before* adding new mechanisms, so that new work builds on measured effects.

### F. Broaden the evidence
* **More domains** (`Domains/household-robot`, blocksworld variants) and **different rule shapes**
  (two-predicate rules such as heavy/heavy-capable; conditional rules).
* **Noisy users:** v2 was only tested with a perfectly truthful simulated user; v1 had one noisy scenario (S10).
* **Real transcripts** instead of scripted statements.
* **Cost-aware clarification:** report accuracy against the number of questions asked and Gemini calls
  (BeliefDB makes about 10 calls per run against 3.4 for transcript).

## 3. How to run the next study without repeating this round's mistakes

1. **Split by rule, not only by wording.** This round's development and confirmatory scenarios used different
   wording, but the development vague rules (flagged, heavy) suited the belief format while the confirmatory ones
   (marked, sealed) did not. Hold out *whole rule types* for confirmation.
2. **Choose development scenarios that include the known hard cases** (object-specific rules, corrections),
   not only the cases the mechanism already handles.
3. **Pre-register before the first confirmatory run** and freeze with `experiments/freeze_v2.py` (adapt the
   file list). Keep the analysis, verifier and resume tooling in the frozen set.
4. **Include a belief-free control for every pipeline change** (this round's "newest wins" transcript arm was
   the right idea; build it into the preregistered design next time, not as a post-freeze addendum).
5. **Size from honest variance:** 6-run development cells understated the variance of the vague scenarios.
   Use at least 12 development runs per cell for power planning.
6. **Plan for infrastructure failure:** use `experiments/resume_confirm_v2.py`; extend the frozen runner's
   network-error markers up front (it did not recognise `ReadError`, the spend-cap 403 or `ConnectError`);
   set a Google Cloud budget alert; keep memory headroom (desktop file indexing used 5 GB during this run).

## 4. Practical starting points

| task | where to start |
|---|---|
| Reword the vague question | `belief_v2.build_vague_question` (and `tests/test_belief_v2.py`) |
| Role-aware beliefs | `relation_registry.agent_world_claims`, `interfaces.Claim`, BeliefDB `Belief` entity + migration |
| Show quotes with beliefs | `prompt.grounded_context_section`, `prompt.SHOW_STATEMENT_QUOTES` |
| Selection scoring | `belief_v2.consistency`, `main._selection_tiebreak`, `accuracy.SELECTION_TIEBREAK` |
| Add a condition | `memory_experiment.SETTINGS` |
| New scenarios / held-out problems | `experiments/make_v2_specs.py`, `experiments/make_heldout_sets.py`, `--verify-domain` |
| Analysis / verification | `experiments/analysis_v2.py`, `experiments/verify_v2.py` (read the pre-registration JSON) |

## 5. Open questions

* Is the v2 loss on sealed/marked rules really about parameter roles, or about the wording of the vague question
  alone? (A1 vs A2 separates them.)
* How much of v2's remaining planning gap to v1 comes from the extra questions rather than the beliefs?
* Does a stronger transcript baseline (selection fix, quoted evidence) erase the contradiction advantage?
  (This round: no, on C4/C5, with +0.52 and +0.38 against the newest-wins transcript.)
* Would a real user, who sometimes answers wrongly, make verification harmful?
