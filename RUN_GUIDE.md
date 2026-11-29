# Running pddlgen + BeliefDB together

Run these from WSL/Linux. Use three terminals.

## 0. One-time setup
- Java 21, Docker, Python 3.12.
- Gemini runs on Vertex AI with Application Default Credentials: `gcloud auth login`,
  `gcloud config set project <PROJECT_ID>`, `gcloud auth application-default login`,
  `gcloud auth application-default set-quota-project <PROJECT_ID>` (once per machine).
- `pddlgen 3/.env` needs `GOOGLE_CLOUD_PROJECT=<PROJECT_ID>`, `GOOGLE_CLOUD_LOCATION=global`, `GEMINI_MODEL`,
  `BELIEFDB_BASE_URL=http://localhost:8080`, `BELIEFDB_ENABLED=true`. No API key.
- Python deps: `cd "pddlgen 3" && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
  (the existing `.venv` may be a Windows venv; recreate it if `bin/python` is missing).
- Fast Downward is already built under `pddlgen 3/downward/builds/release`.

## 1. Terminal A: Postgres
```bash
cd BeliefDB
docker compose up -d postgres
```

## 2. Terminal B: BeliefDB API (first start can take several minutes on OneDrive/WSL)
```bash
cd BeliefDB
GRADLE_USER_HOME=$HOME/.gradle-beliefdb ./gradlew bootRun --no-daemon
```
Ready when you see `Started BeliefDbApplication`. Check: `curl localhost:8080/swagger-ui/index.html -I`.
Optional: `./gradlew test` (30 tests, all pass).

## 3. Terminal C: pddlgen
```bash
cd "pddlgen 3"
.venv/bin/python main.py
```
Prompts, in order:
1. Pick or create a domain (e.g. `blocksworld`), then describe it in plain English. End multi-line input with `END`.
2. Round runs: Gemini generates 6 candidates, and accuracy is computed against `Testcase/`.
3. Optional feedback after each round (`END` to finish). Then answer `y` to continue.

## 4. Where to see the results
| What | Where |
|---|---|
| Accuracy per candidate, matched plans, chosen parents | printed after each round; `Domains/<d>/LOGS/Round<N>_*` |
| Round metadata (incl. `grounded_context_used`) | `Domains/<d>/LOGS/Round<N>*/` and `project_data.json` |
| BeliefDB events and divergence counts | `Domains/<d>/LOGS/dialogue.json` |
| Stored beliefs | `curl localhost:8080/api/v1/grounding/context/<domain>` |
| Divergences / planned acts | `POST /api/v1/grounding/scan/<domain>` and `/plan/<domain>` |
| Swagger UI | http://localhost:8080/swagger-ui/index.html |

## 5. A/B comparison (the experiment)
Run the same domain twice from a fresh start (use `reset_domain.py`, or a new domain name with the same description):
- A: `BELIEFDB_ENABLED=false .venv/bin/python main.py`
- B: `BELIEFDB_ENABLED=true  .venv/bin/python main.py`

Compare `match_count` of the best model per round and the number of rounds to reach full coverage.
To reset BeliefDB between runs: `docker compose down -v` then `up -d postgres`.

## How beliefs are aligned (why divergences can now be detected)
- Shared vocabulary (`relation_registry.py`): subject = action name, relation = `requires`/`forbids`/`adds`/`deletes`
  or their `does_not_*` negation, value = predicate name. The pairs are declared in BeliefDB on first use.
- AGENT_WORLD = the round's top-ranked model read straight from its PDDL (closed world), replaced every round.
- HUMAN_MODEL = description + feedback extracted in that vocabulary; re-extracted whenever the action names change.
  Nothing reaches BeliefDB before Round 1 finishes (there is no vocabulary yet).
- Clarification: up to `BELIEFDB_MAX_QUESTIONS_PER_ROUND` (default 3) TELL/CONFIRM/ASK acts per round, answered with
  `1` (model right), `2` (model wrong), `3` (unsure), or a free-text correction. Blank = ask again next round.
- BeliefDB security on: set `BELIEFDB_TOKEN`, or `BELIEFDB_DEV_TOKEN_SUBJECT` to mint a dev token.

## Tests
- pddlgen: `.venv/bin/pip install pytest && .venv/bin/python -m pytest tests -q` (no Gemini or BeliefDB needed).
- BeliefDB: `./gradlew test` (use `sh ./gradlew test` if `gradlew` is not executable on your filesystem).

## Ideas to improve accuracy
- Tune prompt context size, and tune grounding thresholds (`GroundingProperties`).
- Track predicate arguments in the vocabulary (currently predicate names only, e.g. `requires clear`).

## 6. Long-term memory experiment (multi-session)
Tests whether BeliefDB helps when rules were stated in earlier sessions (days ago) and are not repeated
in the current query. Domain: `Domains/crane-memory` (opaque rules `marked`/`flagged`/`sealed`);
scenarios: `experiments/memory_scenarios.json` (S1 current-context, S2 historical, S3 correction,
S4 conflicting memory, S5 irrelevant history).
```bash
cd "pddlgen 3"
.venv/bin/python memory_experiment.py --verify-domain          # held-out tests separate wrong rules (planner check)
.venv/bin/python memory_experiment.py --runs 1 --rounds 2        # pilot
.venv/bin/python memory_experiment.py --runs 3 --rounds 3        # larger run
```
- Needs BeliefDB built from the current code (V5 migration, CORRECTION_GATED strategy, open human conflicts).
  Restart a BeliefDB started before these changes.
- The simulated human answers from the true PDDL without any LLM call (`ground_truth_oracle.py`);
  questions without a usable answer are closed after 2 attempts.

## 7. Reading results
Both `experiment.py` and `memory_experiment.py` print one line per round and write
`experiments/results/<id>/experiment_summary.md` (rewritten after every round): overall result,
round-wise progress, clarification loop, key insights, historical-memory metrics, verdict.
Full pipeline output per run is in `experiments/results/<id>/logs/`.
