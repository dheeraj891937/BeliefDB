"""Exploratory (NOT pre-registered) analyses of the v2 confirmatory data and the development ablations.

  1. Sensitivity: beliefdb-v2 vs transcript-newest-tiebreak (separate exploratory directory).
  2. Selection mechanism: share of runs whose final model was generated after round 1; how often the
     belief-consistency score changed the first parent relative to the original tie-break.
  3. Failure analysis: most-failed held-out problems per condition (final round).
  4. Dialogue: questions per run by kind, verification outcomes.
  5. Cost: Gemini calls and latency per run.

Usage: python experiments/explore_v2.py <confirm id> [--exploratory <id>] [--dev <id> ...]
Writes experiments/results/<confirm id>/exploratory_v2.md
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from confirmatory_analysis import bootstrap_ci, cliffs_delta, permutation_p  # noqa: E402


def load(exp: str) -> list[dict]:
    d = ROOT / "experiments" / "results" / exp
    return [json.loads(p.read_text("utf-8")) | {"_exp": exp} for p in sorted(d.glob("*/*/run*.json"))
            if not p.name.endswith(".audit.json")]


def score(r):
    if r["status"] == "complete" and r["rounds"]:
        return r["rounds"][-1]["target_accuracy"]
    if r["status"] == "failed" and "InfrastructureError" not in (r.get("error") or "") and "Network" not in (r.get("error") or ""):
        return 0.0
    return None


def workspace(r) -> Path:
    return ROOT / "experiments" / "workspaces" / r["_exp"] / r["entity_id"]


def f(x, d=2):
    return "—" if x is None else f"{x:.{d}f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("confirm")
    ap.add_argument("--exploratory", default=None)
    ap.add_argument("--dev", nargs="*", default=[])
    a = ap.parse_args()
    rng = np.random.default_rng(99)
    runs = load(a.confirm)
    extra = load(a.exploratory) if a.exploratory else []
    L = [f"# Exploratory analyses — {a.confirm}", "",
         "**Not pre-registered.** Explanations and sensitivity checks; not confirmatory evidence.", ""]

    # 1. sensitivity
    if extra:
        L += ["## 1. Sensitivity: v2 vs transcript with a belief-free 'newest candidate wins' tie-break", "",
              "| scenario | v2 n / mean | transcript (original) n / mean | transcript-newest n / mean | Δ v2 − newest [95% CI] | p (perm) | Cliff's δ |",
              "|---|---|---|---|---|---|---|"]
        for s in sorted({r["scenario"] for r in extra}):
            v = np.array([x for r in runs if r["scenario"] == s and r["condition"] == "beliefdb-v2" if (x := score(r)) is not None])
            t = np.array([x for r in runs if r["scenario"] == s and r["condition"] == "transcript" if (x := score(r)) is not None])
            n = np.array([x for r in extra if r["scenario"] == s and r["condition"] == "transcript-newest-tiebreak"
                          if (x := score(r)) is not None])
            if len(v) > 1 and len(n) > 1:
                lo, hi = bootstrap_ci(v, n, lambda x, y: x.mean() - y.mean(), rng)
                L.append(f"| {s} | {len(v)} / {v.mean():.2f} | {len(t)} / {f(t.mean() if len(t) else None)} | {len(n)} / {n.mean():.2f} | "
                         f"{v.mean() - n.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] | {permutation_p(v, n, rng):.4f} | {cliffs_delta(v, n):+.2f} |")
        L.append("")

    # 2. selection mechanism
    L += ["## 2. Selection mechanism", "",
          "Final model generated after round 1 (i.e. not a round-1 model carried through as a parent), and, for v2,",
          "rounds in which the belief-consistency score chose a different first parent than the original tie-break.", "",
          "| condition | runs | final model from round ≥ 2 | rounds where SELECT changed parent 1 | rounds with a tie to break |", "|---|---|---|---|---|"]
    for c in sorted({r["condition"] for r in runs + extra}):
        rs = [r for r in runs + extra if r["condition"] == c and r["status"] == "complete"]
        later = changed = tied = 0
        for r in rs:
            w = workspace(r)
            # origin round of the model in each parent slot: P1/P2 of round r are round r-1's choices
            slots = {}
            final_origin = None
            for rnd in (1, 2, 3):
                try:
                    acc = json.loads((w / "LOGS" / f"Round{rnd}_accuracy.json").read_text("utf-8"))
                except (FileNotFoundError, json.JSONDecodeError):
                    final_origin = None
                    break
                chosen = acc["selection"]["chosen"]
                origins = [rnd if lab.startswith("C") else slots.get(lab, 1) for lab in chosen]
                slots = {"P1": origins[0], "P2": origins[1]}
                final_origin = origins[0]
                cand = acc["candidates"]
                top = max(v["match_count"] for v in cand.values())
                tops = [k for k, v in cand.items() if v["match_count"] == top]
                if len(tops) > 1:
                    tied += 1
                    if max(tops) != chosen[0]:   # the original rule picks the highest label among the tied
                        changed += 1
            later += bool(final_origin and final_origin >= 2)
        L.append(f"| {c} | {len(rs)} | {later}/{len(rs)} | {changed} | {tied} |")
    L.append("")

    # 3. failures
    L += ["## 3. Most-failed held-out problems (final round, all scenarios)", "",
          "| condition | runs | failures per problem (top 6) |", "|---|---|---|"]
    for c in sorted({r["condition"] for r in runs + extra}):
        cnt, n = Counter(), 0
        for r in runs + extra:
            if r["condition"] == c and r["status"] == "complete":
                n += 1
                for k, v in r["rounds"][-1]["heldout"].items():
                    cnt[k] += not v["match"]
        L.append(f"| {c} | {n} | " + ", ".join(f"{k} {v}" for k, v in cnt.most_common(6)) + " |")
    L.append("")

    # 4. dialogue
    L += ["## 4. Clarification dialogue (BeliefDB conditions)", "",
          "| condition | runs | questions/run | by kind | verify answers yes/no/unsure | vague answered |", "|---|---|---|---|---|---|"]
    for c in sorted({r["condition"] for r in runs if r["condition"] != "transcript"}):
        rs = [r for r in runs if r["condition"] == c and r["status"] == "complete"]
        kinds, verify, vague = Counter(), Counter(), 0
        for r in rs:
            for rnd in r["rounds"]:
                for q in (rnd.get("beliefdb") or {}).get("questions", []):
                    kinds[q["kind"]] += 1
                    if q["kind"] == "verify":
                        verify[{"1": "yes", "2": "no"}.get(str(q.get("answer")).strip(), "unsure")] += 1
                    if q["kind"] == "vague":
                        vague += 1
        total = sum(kinds.values())
        L.append(f"| {c} | {len(rs)} | {total / max(1, len(rs)):.1f} | {dict(kinds)} | "
                 f"{verify['yes']}/{verify['no']}/{verify['unsure']} | {vague} |")
    L.append("")

    # 5. cost
    L += ["## 5. Cost per run (Gemini calls, wall-clock latency)", "", "| condition | runs | calls/run | latency s/run |", "|---|---|---|---|"]
    for c in sorted({r["condition"] for r in runs + extra}):
        rs = [r for r in runs + extra if r["condition"] == c and r["status"] == "complete"]
        calls = [sum(x["usage"]["calls"] for x in r["rounds"]) + (r.get("seed") or {}).get("calls", 0) for r in rs]
        lat = [sum(x["latency_s"] for x in r["rounds"]) + (r.get("seed") or {}).get("latency_s", 0) for r in rs]
        L.append(f"| {c} | {len(rs)} | {np.mean(calls):.1f} | {np.mean(lat):.0f} |" if rs else f"| {c} | 0 | — | — |")
    L.append("")

    # dev ablations
    for dev in a.dev:
        dr = load(dev)
        L += [f"## Development: {dev}", "", "| scenario | condition | n | target mean | control mean |", "|---|---|---|---|---|"]
        cells = defaultdict(list)
        for r in dr:
            cells[(r["scenario"], r["condition"])].append(r)
        for (s, c), rs in sorted(cells.items()):
            sc = [x for r in rs if (x := score(r)) is not None]
            ct = [r["rounds"][-1]["control_accuracy"] for r in rs if r["status"] == "complete" and r["rounds"]]
            L.append(f"| {s} | {c} | {len(sc)} | {f(float(np.mean(sc)) if sc else None)} | {f(float(np.mean(ct)) if ct else None)} |")
        L.append("")
    out = ROOT / "experiments" / "results" / a.confirm / "exploratory_v2.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
