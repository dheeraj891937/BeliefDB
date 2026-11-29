# Addendum to `v2-prereg-20261026`: exploratory sensitivity arm (written 2026-10-26, about 03:35 IST)

Written after the freeze and the launch of `confirm-v2-20261026`, **before any confirmatory result was
inspected**. It changes nothing in the pre-registered conditions, hypotheses, analysis or frozen files.

**Why.** Development control runs (`dev-v2-tiebreak`, interim 4 runs per cell) showed that transcript
memory also gains from changing the parent-selection tie-break. With "newest candidate wins", transcript
scored 0.75 on D1-vague-flagged (n = 4), versus 0.00 with the original tie-break (n = 6, `dev-v2-main`).
So part of any v2 advantage on the vague scenarios may come from the selection change (v2's SELECT), not
from the memory itself.

**What.** A separate, exploratory arm, `transcript-newest-tiebreak`, on the confirmatory spec:

* scenarios C1, C2, C3, C4 and C5;
* 12 runs each, 3 rounds;
* results in `experiments/results/confirm-v2-20261026-exploratory/`, a separate directory, so the
  pre-registered inventory and analysis are untouched.

**How it is used.** As a sensitivity analysis only: is v2 still better than the strongest transcript
variant we know of? It is reported descriptively, with the same statistics, and labelled as
post-freeze and exploratory. It is not a confirmatory claim in either direction.

---

# Deviation 1: unrecognised network errors (written 2026-10-26, about 04:10 IST, before any result was inspected)

At 04:05 one confirmatory run (C8-irrelevant-history, transcript, run 1) failed with
`httpx.ReadError: [Errno 104] Connection reset by peer`. Under §4 of the pre-registration this is a network
failure, which must be retried or excluded, never scored. But the frozen runner's marker list
(`memory_experiment._NETWORK_MARKERS`) does not contain `ReadError` or "Connection reset". So the runner
neither retried the run nor marked it as excluded, and as is the analysis would score it 0.

The frozen code is **not** modified. After the main run finishes, `experiments/rerun_network_failures_v2.py`:

* selects only failed runs whose error is a transport-level network error (a fixed list in the script);
* moves their records to `superseded_network_failures/`, where they are kept, not deleted;
* re-runs exactly those cells with the unchanged `run_cell`.

Generation failures (e.g. "did not produce a locally valid batch") are never re-run; they keep their
pre-registered score of 0. Every affected run is listed in the final report.

# Deviation 2: exploratory development ablations paused

At about 04:05 the development ablation batch (`dev-v2-ablations`, exploratory, dev data only) was
stopped. It was competing with the confirmatory run for API and CPU capacity: confirmatory rounds took
about 190 s, against about 80 s on dev. It is resumable with the same command and will be resumed only if
time allows. This does not affect the confirmatory run.

---

# Deviation 3: interruptions and how the run was completed (written 2026-10-31, after the run finished)

The confirmatory run was interrupted twice and completed with `experiments/resume_confirm_v2.py`, which
re-runs only missing, interrupted and infrastructure-failed runs and never re-runs a genuine generation failure.

1. **2026-10-26 04:02, Vertex AI spend cap** (`403 Spend cap breached`). 11 runs failed with the 403, 1 with a
   connection reset, and 6 were interrupted. The run was stopped by hand to avoid recording infrastructure failures.
2. **2026-10-31 01:22, session/machine restart.** The workers and the experiment BeliefDB instance were
   gone. 10 runs were interrupted. At 02:33 available memory fell to about 170 MB because of desktop
   indexing and thumbnail processes, so the file indexer was paused and its helper stopped. No run was lost
   to it.

All 28 affected records (12 infrastructure failures, 16 interrupted) were archived with their workspaces and
logs in `confirm-v2-20261026/superseded_infrastructure/` and re-run from scratch (new workspace, new BeliefDB
entity) with the unchanged frozen code. After the final resume, 398 runs are complete and 2 are genuine
generation failures (C8 transcript run 8; C9 beliefdb-v2 run 12), scored 0 as pre-registered. The same
procedure completed the exploratory arm (60 of 60; 13 records archived).

# Deviation 4: one unplanned interim look (2026-10-31, about 03:23)

At the user's request, descriptive per-cell means were shown while 330 of 400 runs were complete. No test
was run, and nothing about the run, configuration, analysis or reporting was changed because of it. The final
analysis was run on the complete data.

# Not a deviation, but recorded: the exploratory arm and the ablations

The exploratory transcript arm ran to completion. The development ablation batch (`dev-v2-ablations`) did not
run; it remains resumable and is exploratory only.
