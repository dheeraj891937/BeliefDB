"""Re-runs confirmatory runs that failed with a transport-level network error which the frozen runner's
marker list (memory_experiment._NETWORK_MARKERS) does not recognise, e.g. httpx.ReadError
("Connection reset by peer").

The pre-registration defines network/infrastructure failures as retried and excluded, never scored. The
frozen runner misclassifies these few errors as generation failures, which would score them 0. This
script is the documented deviation (see the final report). It:
  * selects ONLY failed runs whose error is one of TRANSPORT_ERRORS (genuine generation failures, e.g. "Gemini
    did not produce a locally valid batch", are never touched and keep their score of 0);
  * moves each failed record (run JSON, audit JSON, detail log) to <results>/superseded_network_failures/
    (preserved, not deleted);
  * re-runs the cell with the frozen, unmodified memory_experiment.run_cell and the experiment's own settings.

Usage: python experiments/rerun_network_failures_v2.py <experiment id> --runs-override "<same as the main run>" [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TRANSPORT_ERRORS = ("ReadError", "Connection reset by peer", "ConnectionResetError", "RemoteProtocolError",
                    "WriteError", "ServerDisconnectedError", "IncompleteRead", "BrokenPipeError")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment")
    ap.add_argument("--runs-override", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    import memory_experiment as m
    from env_utils import load_dotenv

    load_dotenv(ROOT / ".env")
    exp = ROOT / "experiments" / "results" / a.experiment
    cfg = json.loads((exp / "experiment_config.json").read_text(encoding="utf-8"))
    prereg = json.loads((ROOT / "experiments" / "v2_preregistration.json").read_text(encoding="utf-8"))
    spec_file = ROOT / prereg["spec"]
    m.use_spec(spec_file)
    targets = []
    for p in sorted(exp.glob("*/*/run*.json")):
        if p.name.endswith(".audit.json"):
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        error = r.get("error") or ""
        if r["status"] == "failed" and not m.is_network_failure(r) and any(t in error for t in TRANSPORT_ERRORS):
            targets.append((p, r))
    print(f"{len(targets)} run(s) failed with an unrecognised transport error:")
    for p, r in targets:
        print(f"  {r['scenario']} {r['condition']} run{r['run']}: {r['error'][:100]}")
    if a.dry_run or not targets:
        return 0
    args = argparse.Namespace(runs=cfg["runs"], rounds=cfg["rounds"], scenarios="all",
                              conditions=",".join(sorted({c for _, c in cfg["plan"]})), ablations=False,
                              experiment_id=a.experiment, analyze_only=False, verify_domain=False,
                              runs_override=a.runs_override, spec=str(spec_file), workers=1)
    true_text = (ROOT / "Domains" / json.loads(spec_file.read_text("utf-8"))["domain"] / "PDDL" /
                 "True_model.domain.pddl").read_text(encoding="utf-8")
    archive = exp / "superseded_network_failures"
    archive.mkdir(exist_ok=True)
    for p, r in targets:
        tag = f"{r['scenario']}-{r['condition']}-run{r['run']}"
        shutil.move(str(p), archive / f"{tag}.json")
        audit = p.with_suffix(".audit.json")
        if audit.exists():
            shutil.move(str(audit), archive / f"{tag}.audit.json")
        log = ROOT / r["detail_log"]
        if log.exists():
            shutil.copy2(log, archive / f"{tag}.log")
        status = m.run_cell((exp, r["scenario"], r["condition"], r["run"], args, cfg["heldout_truth"], true_text, spec_file))
        print(f"  re-ran {tag}: {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
