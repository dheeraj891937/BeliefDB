"""Freezes the BeliefDB v2 implementation before the confirmatory run.

Writes experiments/v2_freeze_manifest.json (SHA-256 of every file that can change behaviour or analysis:
pipeline code, BeliefDB jar, specs, calibration table, pre-registration, held-out and selection problems)
and copies the code into experiments/archive/code-at-v2-freeze-<date>/. The project is not a git
repository, so this manifest is the version record; verify_v2.py checks it after the run.

Usage: python experiments/freeze_v2.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = sorted(p.name for p in ROOT.glob("*.py"))
EXPERIMENT_FILES = [
    "experiments/analysis_v2.py", "experiments/verify_v2.py", "experiments/confirmatory_analysis.py",
    "experiments/verify_confirmatory.py", "experiments/summarize_v2.py", "experiments/fit_calibration_v2.py",
    "experiments/power_v2.py", "experiments/v2_power_plan.json", "experiments/freeze_v2.py",
    "experiments/make_v2_specs.py", "experiments/make_heldout_sets.py",
    "experiments/memory_scenarios_v2_dev.json", "experiments/memory_scenarios_v2_confirm.json",
    "experiments/belief_calibration_v2.json", "experiments/v2_preregistration.json",
    "experiments/v2_preregistration.md",
]
DOMAIN = "Domains/crane-memory"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    files: dict[str, str] = {}
    for name in CODE + EXPERIMENT_FILES:
        files[name] = sha(ROOT / name)
    for folder in ("PDDL", "Testcase", "HeldoutConfirm", "HeldoutDev"):
        for p in sorted((ROOT / DOMAIN / folder).glob("*.pddl")):
            files[str(p.relative_to(ROOT))] = sha(p)
    jar = ROOT.parent / "BeliefDB" / "build" / "libs" / "beliefdb-1.0-SNAPSHOT.jar"
    files["BeliefDB/build/libs/beliefdb-1.0-SNAPSHOT.jar"] = sha(jar)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    manifest = {"frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "files": files}
    (ROOT / "experiments" / "v2_freeze_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    archive = ROOT / "experiments" / "archive" / f"code-at-v2-freeze-{stamp}"
    archive.mkdir(parents=True)
    for name in CODE + EXPERIMENT_FILES:
        target = archive / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    shutil.copy2(jar, archive / jar.name)
    shutil.make_archive(str(archive / "beliefdb-src"), "gztar", ROOT.parent / "BeliefDB", "src")
    shutil.copy2(ROOT / "experiments" / "v2_freeze_manifest.json", archive / "v2_freeze_manifest.json")
    digest = sha(ROOT / "experiments" / "v2_freeze_manifest.json")
    print(f"Frozen {len(files)} files; manifest sha256 {digest}; archive {archive.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
