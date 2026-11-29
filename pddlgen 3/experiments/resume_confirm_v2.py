"""Safely resumes the BeliefDB v2 confirmatory run (or its exploratory arm) after an interruption.

The run on 2026-10-26 stopped when the Vertex AI project hit its spend cap (HTTP 403 "Spend cap breached").
The frozen runner would treat those 403s as scored failures, and its own resume would also re-run genuine
generation failures. This script applies the pre-registered rule exactly:

  complete run                                   -> kept, never re-run
  missing run                                    -> run
  interrupted run (status "running")             -> record archived, re-run
  infrastructure failure (spend cap / 403 / quota,
    network or transport error, InfrastructureError,
    anything memory_experiment.is_network_failure
    recognises)                                   -> record archived, re-run
  any other failure (e.g. generation failure)    -> kept, scored 0, never re-run

Archived records (run JSON, audit JSON, detail log, workspace) go to <results>/superseded_infrastructure/.
Runs use the frozen, unmodified memory_experiment.run_cell. Before anything runs, the script checks that
every file in experiments/v2_freeze_manifest.json is unchanged, that BeliefDB answers, and that one Gemini
call succeeds.

Usage:
  export BELIEFDB_BASE_URL=http://localhost:8081
  python experiments/resume_confirm_v2.py confirm-v2-20261026 --workers 8
  python experiments/resume_confirm_v2.py confirm-v2-20261026-exploratory --workers 4
  add --dry-run to only print the plan.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
INFRA_MARKERS = ("Spend cap", "403 PERMISSION_DENIED", "429 RESOURCE_EXHAUSTED", "RESOURCE_EXHAUSTED", "Quota exceeded",
                 "InfrastructureError", "ReadError", "Connection reset", "ConnectionResetError", "RemoteProtocolError",
                 "WriteError", "ServerDisconnected", "IncompleteRead", "BrokenPipe", "ConnectionError", "Timeout",
                 "timed out", "SSLError", "NameResolution", "TransportError", "ConnectError", "RemoteDisconnected",
                 "BeliefDbUnavailable", "client has been closed")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_ok() -> list[str]:
    manifest = json.loads((ROOT / "experiments" / "v2_freeze_manifest.json").read_text(encoding="utf-8"))
    return [n for n, h in manifest["files"].items()
            if sha((ROOT.parent / n) if n.startswith("BeliefDB/") else (ROOT / n)) != h]


def preflight() -> str | None:
    import requests

    import config
    from gemini_client import make_client
    try:
        requests.get(f"{config.BELIEFDB_BASE_URL}/api/v1/grounding/divergences", params={"entityId": "preflight"}, timeout=5)
    except requests.RequestException as exc:
        return f"BeliefDB not reachable at {config.BELIEFDB_BASE_URL}: {exc}"
    client = make_client()
    try:
        client.models.generate_content(model=config.MODEL_NAME, contents="Reply with OK.")
    except Exception as exc:  # spend cap, auth, network
        return f"Gemini call failed: {type(exc).__name__}: {str(exc)[:200]}"
    return None


def classify(record: dict, is_network_failure) -> str:
    if record["status"] == "complete":
        return "complete"
    if record["status"] == "running":
        return "interrupted"
    error = record.get("error") or ""   # the error message only: tracebacks contain arbitrary numbers and paths
    if is_network_failure(record) or any(m in error for m in INFRA_MARKERS):
        return "infrastructure"
    return "kept_failure"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    from env_utils import load_dotenv
    load_dotenv(ROOT / ".env")
    import memory_experiment as m

    exp = ROOT / "experiments" / "results" / a.experiment
    cfg = json.loads((exp / "experiment_config.json").read_text(encoding="utf-8"))
    prereg = json.loads((ROOT / "experiments" / "v2_preregistration.json").read_text(encoding="utf-8"))
    spec_file = ROOT / prereg["spec"]
    spec = m.use_spec(spec_file)
    if cfg["spec_sha256"] != sha(spec_file):
        print("Refusing: the experiment was not run on the frozen confirmatory spec.")
        return 2
    # cells and run counts: the pre-registration for the confirmatory directory, else the experiment's own plan
    if a.experiment == "confirm-v2-20261026":
        wanted = {(s, c): n for s, d in prereg["runs_per_cell"].items() for c, n in d.items()}
    else:
        wanted = {(s, c): cfg["runs"] for s, c in cfg["plan"]}
    plan, counts, archive = [], {}, exp / "superseded_infrastructure"
    order = [(s, c) for s, c in cfg["plan"] if (s, c) in wanted]
    for run_index in range(1, max(wanted.values()) + 1):
        for s, c in order:
            if run_index > wanted[(s, c)]:
                continue
            path = exp / s / c / f"run{run_index}.json"
            if path.exists():
                try:
                    kind = classify(json.loads(path.read_text(encoding="utf-8")), m.is_network_failure)
                except json.JSONDecodeError:
                    kind = "interrupted"
            else:
                kind = "missing"
            counts[kind] = counts.get(kind, 0) + 1
            if kind in ("missing", "interrupted", "infrastructure"):
                plan.append((s, c, run_index, kind, path))
    print(f"{a.experiment}: {counts}; to run: {len(plan)}")
    if a.dry_run or not plan:
        return 0
    changed = frozen_ok()
    if changed:
        print(f"Refusing: frozen files changed since the freeze: {changed}")
        return 2
    problem = preflight()
    if problem:
        print(f"Refusing to start: {problem}")
        return 2
    archive.mkdir(exist_ok=True)
    true_text = (ROOT / "Domains" / spec["domain"] / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
    args = argparse.Namespace(runs=cfg["runs"], rounds=cfg["rounds"], scenarios="all",
                              conditions=",".join(sorted({c for _, c in cfg["plan"]})), ablations=False,
                              experiment_id=a.experiment, analyze_only=False, verify_domain=False,
                              runs_override="", spec=str(spec_file), workers=a.workers)
    jobs = []
    for s, c, run_index, kind, path in plan:
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8")) if kind != "interrupted" else {}
            tag = f"{s}-{c}-run{run_index}-{kind}"
            shutil.move(str(path), archive / f"{tag}.json")
            audit = path.with_suffix(".audit.json")
            if audit.exists():
                shutil.move(str(audit), archive / f"{tag}.audit.json")
            entity = record.get("entity_id")
            if entity and (ROOT / "experiments" / "workspaces" / a.experiment / entity).is_dir():
                shutil.copytree(ROOT / "experiments" / "workspaces" / a.experiment / entity, archive / f"{tag}-workspace")
            log = exp / "logs" / f"{s}-{c}-run{run_index}.log"
            if log.exists():
                shutil.copy2(log, archive / f"{tag}.log")
        jobs.append((exp, s, c, run_index, args, cfg["heldout_truth"], true_text, spec_file))
    os.environ["PLANNER_WORKERS"] = str(max(2, (os.cpu_count() or 4) // max(1, a.workers)))
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        statuses = list(pool.map(m.run_cell, jobs))
    print(f"Done: {dict((x, statuses.count(x)) for x in set(statuses))}. Re-run this script to retry any new infrastructure failures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
