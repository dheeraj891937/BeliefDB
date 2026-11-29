"""Development-evidence report for BeliefDB v2 (exploratory: these data were used for debugging and design
decisions, so nothing here is confirmatory).

Sources: dev-v2-main (transcript, v1, v2 without SELECT), dev-v2-select (v2 with SELECT = the frozen
switch set, but default calibration), dev-v2-tiebreak (belief-free 'newest wins' controls),
dev-v2-ablations (if present). Usage: python experiments/dev_report_v2.py  -> experiments/results/dev_v2_report.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
import belief_metrics as bm  # noqa: E402
from confirmatory_analysis import bootstrap_ci, permutation_p  # noqa: E402

ARMS = [  # (label, experiment, condition)
    ("transcript", "dev-v2-main", "transcript"),
    ("v1", "dev-v2-main", "beliefdb"),
    ("v2 without SELECT", "dev-v2-main", "beliefdb-v2"),
    ("v2 (frozen switch set)", "dev-v2-select", "beliefdb-v2"),
    ("transcript + newest-wins", "dev-v2-tiebreak", "transcript-newest-tiebreak"),
    ("v2 without SELECT + newest-wins", "dev-v2-tiebreak", "beliefdb-v2-newest-tiebreak"),
]
SCENARIOS = ["D1-vague-flagged", "D2-vague-heavy", "D3-long-history", "D4-conflict-marked", "D5-all-in-query", "D6-irrelevant-history"]


def runs(exp, scenario, condition):
    d = ROOT / "experiments" / "results" / exp / scenario / condition
    return [json.loads(p.read_text("utf-8")) for p in sorted(d.glob("run*.json")) if not p.name.endswith(".audit.json")]


def score(r):
    if r["status"] == "complete" and r["rounds"]:
        return r["rounds"][-1]["target_accuracy"]
    return 0.0 if r["status"] == "failed" and "locally valid" in (r.get("error") or "") else None


def arr(rs, key=None):
    if key is None:
        return np.array([x for r in rs if (x := score(r)) is not None], dtype=float)
    return np.array([r["rounds"][-1][key] for r in rs if r["status"] == "complete" and r["rounds"][-1][key] is not None], dtype=float)


def main() -> int:
    rng = np.random.default_rng(5)
    L = ["# BeliefDB v2 — development evidence (exploratory)", "",
         "Development scenarios D1–D6, held-out set `HeldoutDev/`, 3 rounds. **These data were used to debug, select",
         "features and fit the calibration table, so every number here is exploratory.** Generation failures score 0;",
         "network/infrastructure failures are excluded. Δ and p compare each arm with `transcript` (unpaired",
         "permutation test, 95% bootstrap CI); with 6 runs per cell they are indicative only.", "",
         "## Planning accuracy (final-round target accuracy; mean [95% CI], n)", "",
         "| scenario | " + " | ".join(a[0] for a in ARMS) + " |", "|---|" + "---|" * len(ARMS)]
    for s in SCENARIOS:
        cells = []
        for label, exp, cond in ARMS:
            x = arr(runs(exp, s, cond))
            if not len(x):
                cells.append("—")
                continue
            idx = rng.integers(0, len(x), (5000, len(x)))
            lo, hi = np.percentile(x[idx].mean(1), [2.5, 97.5])
            cells.append(f"{x.mean():.2f} [{lo:.2f}, {hi:.2f}] n={len(x)}")
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    L += ["", "## Difference from transcript (Δ [95% CI], permutation p)", "",
          "| scenario | " + " | ".join(a[0] for a in ARMS[1:]) + " |", "|---|" + "---|" * (len(ARMS) - 1)]
    for s in SCENARIOS:
        t = arr(runs("dev-v2-main", s, "transcript"))
        cells = []
        for label, exp, cond in ARMS[1:]:
            x = arr(runs(exp, s, cond))
            if len(x) < 2 or len(t) < 2:
                cells.append("—")
                continue
            lo, hi = bootstrap_ci(x, t, lambda a, b: a.mean() - b.mean(), rng)
            cells.append(f"{x.mean() - t.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] p={permutation_p(x, t, rng):.3f}")
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    L += ["", "## Control-problem accuracy (final round, mean)", "",
          "| scenario | " + " | ".join(a[0] for a in ARMS) + " |", "|---|" + "---|" * len(ARMS)]
    for s in SCENARIOS:
        L.append(f"| {s} | " + " | ".join(
            (f"{x.mean():.2f}" if len(x := arr(runs(exp, s, cond), 'control_accuracy')) else "—") for _, exp, cond in ARMS) + " |")
    L += ["", "## Belief quality (BeliefDB arms; D1–D4, final round)", "",
          "| arm | runs | precision | beliefs/run | coverage structured | coverage any | Brier | ECE | distractors excluded |",
          "|---|---|---|---|---|---|---|---|---|"]
    for label, exp, cond in ARMS:
        if cond.startswith("transcript"):
            continue
        rs = [r for s in SCENARIOS[:4] for r in runs(exp, s, cond)]
        b = bm.summarize(rs)
        f = lambda v, d=2: "—" if v is None else f"{v:.{d}f}"
        L.append(f"| {label} | {b['runs']} | {f(b['precision'], 3)} | {f(b['beliefs_per_run'], 1)} | {f(b['coverage_structured'])} | "
                 f"{f(b['coverage_any'])} | {f(b['calibration']['brier'], 3)} | {f(b['calibration']['ece'], 3)} | "
                 f"{b['scope']['distractors_excluded']}/{b['scope']['distractors']} |")
    abl = ROOT / "experiments" / "results" / "dev-v2-ablations"
    done = [r for d in abl.glob("*/*") if d.is_dir() for r in runs("dev-v2-ablations", d.parent.name, d.name)
            if r["status"] == "complete"] if abl.exists() else []
    if abl.exists() and not done:
        L += ["", "## Ablations", "", "Not available: the per-switch ablation batch (`dev-v2-ablations`) was paused before any run",
              "completed, to give the confirmatory run capacity, and could not be resumed after the Gemini spend cap was",
              "reached. Resume with the command in `v2_final_report.md`."]
    elif abl.exists():
        L += ["", "## Ablations (dev-v2-ablations; each switch removed from the frozen switch set on the scenarios it targets)", "",
              "| scenario | condition | n complete | target mean |", "|---|---|---|---|"]
        for d in sorted(abl.glob("*/*")):
            if d.is_dir() and d.parent.name != "logs":
                x = arr(runs("dev-v2-ablations", d.parent.name, d.name))
                L.append(f"| {d.parent.name} | {d.name} | {len(x)} | {x.mean():.2f} |" if len(x) else f"| {d.parent.name} | {d.name} | 0 | — |")
    cal = json.loads((ROOT / "experiments" / "belief_calibration_v2.json").read_text("utf-8"))
    L += ["", "## Calibration table (fit on development v2 runs, all rounds; frozen)", "",
          "| category | fitted confidence | dev evidence (true / n) |", "|---|---|---|"]
    for k, v in cal["confidence"].items():
        src = {"verified": "grounded", "clarified": "grounded"}.get(k, k)
        c = cal["counts"].get(src, {})
        L.append(f"| {k} | {v} | {c.get('true', '—')} / {c.get('n', '—')} |")
    L += ["", "Calibration caveat: almost every presented v2 belief carries confidence 0.85-0.99 and almost all are true, so",
          "Brier/ECE here mainly reflect high precision; with so few false beliefs the reliability table has little",
          "resolution below 0.9. The `unclear` category had no development data and keeps its default."]
    out = ROOT / "experiments" / "results" / "dev_v2_report.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
