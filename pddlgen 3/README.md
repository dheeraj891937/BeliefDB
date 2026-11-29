# PDDLGen + BeliefDB: iterative PDDL domain generation with structured conversational memory

PDDLGen generates alternative PDDL domain models with Gemini (Vertex AI), evaluates them with the
Fast Downward planner against a hidden ground-truth domain, and keeps the strongest models across
rounds. **BeliefDB** (a separate Spring Boot service, `../BeliefDB`) gives the generator a structured,
auditable memory of what the user said in earlier sessions: beliefs as (activity, relation, predicate)
triples with time, provenance and confidence, contradiction tracking, and clarification questions.

This README covers the system, the BeliefDB v2 improvements, the memory experiments, and how to
reproduce every result. Results are summarised in [Results](#results); the full write-up is
[`experiments/v2_final_report.md`](experiments/v2_final_report.md).

---

## 1. Architecture

```
                       user query + earlier-session statements
                                      │
               ┌──────────────────────┴───────────────────────┐
               │ transcript condition          BeliefDB condition
               │ (raw history in prompt)       ┌──────────────────────────────────────────┐
               │                               │ belief_parser   statement → claims        │
               │                               │   (+ v2: scope, relevance, vague hint)   │
               │                               │ BeliefDB        store / revise / detect   │
               │                               │   divergences + human contradictions     │
               │                               │ clarification   ≤3 questions per round   │
               │                               │   (+ v2: vague + verification questions) │
               │                               └───────────────┬──────────────────────────┘
               ▼                                               ▼
      round_generator.py  ── Gemini: 6 new candidates (+2 preserved parents from round 2) ──┐
                                                                                            ▼
      accuracy.py  ── Fast Downward on 16 selection problems → choose 2 parents ── (+ v2 SELECT tie-break)
                                                                                            │
      main.sync_agent_world ── selected model → AGENT_WORLD beliefs in BeliefDB ◄────────────┘
```

* **Generation** (`round_generator.py`, `prompt.py`, `gemini_client.py`): Gemini 3.x via the official
  `google-genai` SDK on Vertex AI with Application Default Credentials (no API key).
* **Evaluation / selection** (`accuracy.py`): every candidate is run with Fast Downward on the selection
  problems (`Domains/<domain>/Testcase/`); the two parents are chosen by coverage.
* **Memory**: `beliefdb_client.py` (HTTP client), `belief_parser.py` (extraction + action alignment),
  `relation_registry.py` (relation pairs, PDDL → closed-world claims), `clarification.py` (dialogue),
  `belief_v2.py` (v2 behaviours), `main.py` (wiring: `record_human_statement`, `ground_before_round`,
  `sync_agent_world`).
* **Simulated user** (`ground_truth_oracle.py`): answers clarification questions deterministically from the
  true model (no LLM). Used by the experiments only.
* **BeliefDB service** (`../BeliefDB`, Java 21, Spring Boot, PostgreSQL): beliefs, perspectives
  (HUMAN_MODEL / AGENT_WORLD), revision strategies (weighted, correction-gated), divergence scan,
  cost-aware grounding acts, human-conflict tracking, audit log.

## 2. Key files

```text
main.py                  Interactive workflow and all BeliefDB wiring
config.py                Gemini, BeliefDB and feature-switch configuration
belief_v2.py             BeliefDB v2 behaviours (all behind switches)
belief_parser.py         Statement → claims (v1 parse, v2 parse_statement), action alignment
clarification.py         Grounding dialogue: conflicts, vague statements, divergences, verification
beliefdb_client.py       BeliefDB HTTP client
relation_registry.py     Relation pairs; PDDL model → closed-world AGENT_WORLD claims
ground_truth_oracle.py   Deterministic simulated user (experiments only)
prompt.py                Generation prompts, grounded-context rendering
round_generator.py       Round orchestration (6 new + 2 preserved)
accuracy.py              Planner evaluation, ranking, parent selection (+ optional tie-break hook)
memory_experiment.py     Memory experiment runner (conditions, scenarios, held-out evaluation)
belief_metrics.py        Belief precision / coverage / calibration / scope metrics
experiments/             Specs, analysis, verification, pre-registrations, results, archives
tests/                   Unit, regression (v1 compatibility) and integration-style tests
```

## 3. Setup

### Gemini on Vertex AI (official SDK, ADC — no API key)

```bash
gcloud auth login
gcloud config set project PROJECT_ID
gcloud auth application-default login
gcloud auth application-default set-quota-project PROJECT_ID
export GOOGLE_CLOUD_PROJECT=$(gcloud config get-value project)
export GOOGLE_CLOUD_LOCATION=global        # gemini-3.x models are not served from us-central1
```

or in `.env`:

```text
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=global
GEMINI_MODEL=gemini-3.6-flash
GEMINI_MAX_OUTPUT_TOKENS=40000
```

### Python

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
```

Fast Downward is expected in `downward/` (`downward/fast-downward.py`).

### BeliefDB

```bash
cd ../BeliefDB
docker compose up -d postgres                  # PostgreSQL
./gradlew bootJar                              # builds build/libs/beliefdb-1.0-SNAPSHOT.jar
java -jar build/libs/beliefdb-1.0-SNAPSHOT.jar # default port 8080
```

The experiments used a separate instance on port 8081 with its own database (`beliefdb_experiments`),
so that experiment entities never mix with interactive use:

```bash
SERVER_PORT=8081 SPRING_DATASOURCE_URL=jdbc:postgresql://localhost:5432/beliefdb_experiments \
  java -jar build/libs/beliefdb-1.0-SNAPSHOT.jar
export BELIEFDB_BASE_URL=http://localhost:8081   # REQUIRED for experiments (default is 8080)
```

The v2 Python code needs the current jar (it uses `POST /api/v1/grounding/beliefs/{id}/ground` and the
`supersede` field of the outcome request). The jar used for the earlier v1 results is archived in
`experiments/archive/code-at-confirm-20261025/`.

## 4. Running

Interactive tool:

```bash
.venv/bin/python main.py
```

Each round writes `Domains/<domain>/PDDL/Round<N>/` (candidates, descriptions, `round_input.json`) and
`Domains/<domain>/LOGS/Round<N>_accuracy.json` (per-candidate planner results and the selection).

## 5. Configuration switches (`config.py`)

| switch | default | effect |
|---|---|---|
| `BELIEFDB_ENABLED` | True | use BeliefDB memory in the interactive tool |
| `BELIEFDB_MAX_QUESTIONS_PER_ROUND` | 3 | clarification budget per round |
| `BELIEFDB_V2_HYBRID` | False | statements about this domain that yield no belief are passed verbatim to the generator |
| `BELIEFDB_V2_SCOPE` | False | extractor labels each statement `this_domain` / `other_system` / `unrelated` / `unclear`; other-system and unrelated statements never become beliefs; unclear ones get low confidence and are verified |
| `BELIEFDB_V2_VAGUE` | False | once a model exists, ask a multi-select question: which of the model's actions a vague statement restricts |
| `BELIEFDB_V2_VERIFY` | False | ask the user to verify unverified history beliefs that the model has adopted (or whose scope is unclear) |
| `BELIEFDB_V2_REVISION` | False | a confirmation supersedes a contradicting belief (correction-gated) instead of leaving a conflict |
| `BELIEFDB_V2_CALIBRATE` | False | belief confidence from a frozen per-category table (`experiments/belief_calibration_v2.json`, fit on development data only) |
| `BELIEFDB_V2_SELECT` | False | among candidates tied on selection accuracy, prefer the model that agrees with more of the user's active beliefs (confidence-weighted); never overrides selection accuracy |
| `SELECTION_TIEBREAK_MODE` | None | exploratory control only: `"newest"` breaks ties in favour of new candidates without beliefs |

**All v2 switches off reproduces v1 exactly**; `tests/test_v1_compat.py` checks this against the archived
v1 code (parent selection, prompt rendering, divergence dialogue). The experiment runner sets the switches
per condition (`memory_experiment.SETTINGS`), so `config.py` defaults do not affect experiments.

## 6. Memory experiments

### Design

* Domain `Domains/crane-memory`: blocks, tables, cranes, with four hidden rules (`heavy`, `marked`,
  `flagged`, `sealed`). The 16 selection problems (`Testcase/`) are verified **not** to distinguish any
  rule variant, so a rule can only be learned from what the user said.
* Held-out problems (never copied into a run's workspace): `Heldout/` (v1 study), `HeldoutDev/`
  (v2 development), `HeldoutConfirm/` (v2 confirmation). Each set is planner-verified to separate every
  wrong rule variant from the true model (`--verify-domain`). Generated by `experiments/make_heldout_sets.py`.
* Scenarios: earlier-session statements (true rules, outdated statements and corrections, contradictions,
  vague statements, other-system distractors, chatter) plus the current query. Specs:
  `memory_scenarios.json` (v1 study), `memory_scenarios_v2_dev.json` (6 dev scenarios),
  `memory_scenarios_v2_confirm.json` (9 confirmatory scenarios, fresh wording and distractors), built by
  `experiments/make_v2_specs.py`.
* Conditions: `transcript` (raw history in the prompt), `beliefdb` (v1), `beliefdb-v2` (all v2 switches),
  plus ablations `beliefdb-v2-no-<switch>`, `beliefdb-v1-plus-<switch>`, and the tie-break controls.
* Primary outcome: final-round (round 3) accuracy on the scenario's target held-out problems. Also
  reported: control-problem accuracy and accuracy on all 13 held-out problems.

### Commands

```bash
export BELIEFDB_BASE_URL=http://localhost:8081
# planner check of a held-out set (selection problems must separate nothing)
.venv/bin/python memory_experiment.py --verify-domain --spec experiments/memory_scenarios_v2_confirm.json
# a run (resumable: completed cells are skipped)
.venv/bin/python memory_experiment.py --spec experiments/memory_scenarios_v2_dev.json \
    --conditions transcript,beliefdb,beliefdb-v2 --runs 6 --rounds 3 --workers 8 --experiment-id dev-v2-main
# descriptive summary / belief metrics
.venv/bin/python experiments/summarize_v2.py dev-v2-main
```

### Metrics (`belief_metrics.py`) — reported separately from planning accuracy

* **Belief precision**: of the beliefs presented to the generator in the final round that came from earlier
  statements or clarification answers (not the current query), the share true under the ground truth
  (indeterminate beliefs excluded).
* **Coverage**: of the earlier statements that are relevant and still valid, the share that reached the
  generator — *structured* (as an active belief) and *any form* (also verbatim fallback, open conflict,
  or a clarification answer on that rule).
* **Calibration**: Brier score and expected calibration error (5 equal-width bins on [0.5, 1]) of the
  shown confidence against correctness, with the reliability table.
* **Scope decisions**: other-system statements kept out of the store; relevant statements wrongly excluded.

### Confirmatory protocol (v2)

1. Development only on `memory_scenarios_v2_dev.json` + `HeldoutDev/` (debugging, feature selection,
   calibration fit: `experiments/fit_calibration_v2.py`, sample size: `experiments/power_v2.py`).
2. Pre-registration: `experiments/v2_preregistration.md` (human-readable) and
   `experiments/v2_preregistration.json` (machine-readable; read by the analysis).
3. Freeze: `experiments/freeze_v2.py` → `experiments/v2_freeze_manifest.json` (SHA-256 of code, jar, specs,
   calibration table, pre-registration, problems) and a code snapshot in `experiments/archive/`.
4. One confirmatory run on `memory_scenarios_v2_confirm.json` + `HeldoutConfirm/`, then
   `experiments/analysis_v2.py <id>` and the independent `experiments/verify_v2.py <id>`.
5. If the run is interrupted, resume it **only** with `experiments/resume_confirm_v2.py <id>`. It re-runs
   missing, interrupted and infrastructure-failed runs (archiving their records first). It never re-runs
   a generation failure, and it refuses to start if a frozen file changed or Gemini/BeliefDB are
   unavailable. Re-invoking `memory_experiment.py` would re-run every non-complete run, including
   generation failures, which the pre-registration scores 0.

## 7. Tests

```bash
.venv/bin/python -m pytest tests -q
```

`test_belief_v2.py` (v2 behaviours with a fake BeliefDB), `test_belief_select.py` (selection tie-break),
`test_belief_metrics.py` (metrics, scope policy), `test_v1_compat.py` (v2 off == archived v1),
`test_clarification.py`, `test_belief_sync.py`, `test_ground_truth_oracle.py`, `test_relation_registry.py`,
`test_client_prompt_accuracy.py`, `test_validation_speed.py`. BeliefDB's own tests: `cd ../BeliefDB && ./gradlew test`.

## 8. Generated artifacts

```text
experiments/results/<id>/<scenario>/<condition>/run<N>.json   per-run record (rounds, held-out verdicts, beliefs shown, questions)
experiments/results/<id>/<scenario>/<condition>/run<N>.audit.json  BeliefDB audit chain (BeliefDB conditions)
experiments/results/<id>/logs/                                 per-run detail logs
experiments/results/<id>/analysis_v2.{md,json}                 pre-registered analysis
experiments/results/<id>/verification_v2/                      independent verification
experiments/workspaces/<id>/<entity>/                          each run's isolated workspace (PDDL, logs, dialogue)
experiments/archive/                                           frozen code snapshots behind each result set
```

## Results

Full report: [`experiments/v2_final_report.md`](experiments/v2_final_report.md). Pre-registered analysis:
`experiments/results/confirm-v2-20261026/analysis_v2.md`. Independent verification: 14 of 15 checks pass (the
one non-pass is the expected count of 2 generation failures). Development tables:
[`experiments/results/dev_v2_report.md`](experiments/results/dev_v2_report.md).

**BeliefDB v2 is not generally better than transcript memory.** Confirmatory experiment
`confirm-v2-20261026`: 400 pre-registered runs (398 complete, 2 generation failures scored 0), fresh
scenarios and a fresh held-out set, preregistered tests, Holm correction.

| hypothesis | scenario | v2 | transcript | Δ [95% CI] | result |
|---|---|---|---|---|---|
| H1 | C1 vague (marked) | 0.28 | 0.28 | +0.00 [−0.18, +0.18] | not supported |
| H2 | C2 vague (sealed) | 0.53 | 0.78 | −0.25 [−0.45, −0.05] | not supported (Holm p = 0.094) |
| H3 | C4 conflict (marked) | 0.93 | 0.57 | +0.37 [+0.23, +0.50] | **supported** |
| H4 | C5 conflict (flagged) | 1.00 | 0.42 | +0.57 [+0.38, +0.78] | **supported** |

Non-inferiority (margin 0.10): C3, C7, C8 non-inferior; C9 inconclusive (Δ +0.02, CI [−0.13, +0.13]).
Secondary: v2 and v1 do not differ in planning accuracy; transcript is clearly better on the correction
scenario C6 (0.92 vs 0.54).

**Belief quality** (reported separately): precision 0.911 → **0.984**, any-form coverage 0.62 → **1.00**, Brier
0.080 → **0.013**, ECE 0.040 → **0.011**, other-system statements excluded 87/87, relevant statements wrongly
excluded 0/189.

**Reading.** BeliefDB's confirmed advantage is **contradicting statements** (also in the earlier v1 study);
v2 makes its beliefs more accurate and better calibrated, but does not improve planning over v1, and it is
worse than transcript when a rule must apply to one specific object of an action (sealed/marked rules,
corrections). The large development gains on vague statements did not carry over to fresh scenarios.
The leading explanation (a belief cannot say which action parameter a rule constrains) is an untested
hypothesis.

## Limitations

* The development gains for v2 did not transfer to the confirmatory scenarios (see Results). Per-switch
  ablations were not run, so each switch's individual contribution is unmeasured.
* One synthetic domain, and a deterministic, truthful simulated user. Noisy users were tested only in v1 (S10).
* Triples cannot express which action parameter a rule constrains (object grounding), or rules involving
  two predicates (the heavy-crane rule). Both remain failure classes for BeliefDB and transcript alike.
* `SELECT` amplifies the beliefs it is given, including unverified extraction errors. It is only safe
  together with `SCOPE` and `VERIFY`.
* `SELECT` also fixes a pipeline cap that transcript memory suffers from. The pre-registered comparison is
  system against system as built; the separation of selection from memory effects is exploratory.
* Calibration has little resolution: almost all v2 beliefs are true, and `unclear` had no development data.
* BeliefDB conditions make more Gemini calls per run than transcript (extraction, alignment,
  clarification).

## Future Directions (Not Yet Implemented)

These are **not implemented**; they are ideas suggested by the failure analysis.

* **Reword the vague-statement question** so it names the role of the object ("the block being moved" vs
  "the block being stacked onto"), then re-test on fresh scenarios. This is the most direct test of the
  explanation for v2's losses on sealed/marked rules (not run: the frozen experiment forbids changes).
* **Parameter-aware beliefs.** Add a role to each triple, e.g. `stack forbids marked(?target)`, so
  object-grounding errors become detectable divergences.
* **Conditional / multi-predicate rules.** For example `pick-up requires heavy-capable WHEN heavy`, as
  first-class beliefs instead of half-rules.
* **Belief-aware candidate generation.** Give the generator a checklist of verified beliefs it must satisfy,
  and reject candidates that contradict verified beliefs before selection.
* **Selection test generation.** Synthesise small planning problems that distinguish candidate models on
  the user's beliefs, so selection can use behaviour, not only claims.
* **A transcript-side analogue of SELECT** (an LLM judge that checks candidates against the transcript), for
  a fairer test of memory against memory.
* **Noisy and adversarial users** for v2. Calibration of the user's own reliability.
* **A cost-aware clarification budget** that trades question cost against expected accuracy gain.
* **More domains** (household-robot, blocksworld variants), and real user transcripts.

---

## Appendix: PDDLGen round workflow (unchanged)

**Round 1** — Gemini generates six candidates `C1`–`C6`, each a complete PDDL domain plus a plain-language
explanation; each is evaluated on every problem in `Testcase/`; two parents are selected by maximum
combined coverage.

**Round 2 and later** — eight models are evaluated: the two preserved parents `P1`, `P2` and six new
candidates. The two strongest by combined coverage are carried forward. Preserved parents win ties against
new candidates unless `BELIEFDB_V2_SELECT` is on (or the exploratory `SELECTION_TIEBREAK_MODE`).

Accuracy output per round lists the exact matched plans (also in `Domains/<domain>/LOGS/Round<N>_accuracy.json`);
each candidate's explanation is in `Domains/<domain>/PDDL/Round<N>/C<k>.description.txt`. Testcases go in
`Domains/<domain>/Testcase/` (`.pddl` / `.PDDL`); paths are normalised so `p01.pddl` and
`Domains/<domain>/Testcase/p01.pddl` are the same testcase.
