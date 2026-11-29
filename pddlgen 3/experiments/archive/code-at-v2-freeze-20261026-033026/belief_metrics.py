"""Belief-quality metrics for the BeliefDB v2 study, computed from the per-run result files that
memory_experiment.py writes. Reported separately from planning accuracy.

  precision    of the beliefs BeliefDB presented to the generator that came from earlier statements or
               from clarification answers (not the current query), the share that is true under the
               ground-truth model. Beliefs whose truth is indeterminate are excluded.
  coverage     of the earlier statements that are relevant and still valid (validity current /
               conflict-true), the share that reached the generator: structured = as an active belief;
               any = also verbatim fallback, an open conflict, or a clarification answer on the rule.
  calibration  agreement between the confidence shown with each belief and whether it is true:
               Brier score, expected calibration error (5 equal-width bins on [0.5, 1]) and the
               reliability table.
  scope        extraction-time scope decisions on the history (v2 conditions only).
"""

from __future__ import annotations

from typing import Any, Iterable

CURRENT = {"current", "conflict-true"}
BINS = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0001)]


def final_round(run: dict[str, Any]) -> dict[str, Any] | None:
    rounds = [r for r in run.get("rounds", []) if r.get("beliefdb")]
    return rounds[-1] if rounds else None


def presented(run: dict[str, Any], origins=("history", "dialogue")) -> list[dict[str, Any]]:
    rnd = final_round(run)
    return [b for b in (rnd["beliefdb"].get("presented_beliefs") or []) if b["origin"] in origins] if rnd else []


def precision_counts(run: dict[str, Any]) -> tuple[int, int]:
    """(true beliefs, determinate beliefs) presented in the final round."""
    determinate = [b for b in presented(run) if b["truth"] is not None]
    return sum(1 for b in determinate if b["truth"] is True), len(determinate)


def coverage_flags(run: dict[str, Any]) -> list[dict[str, bool]]:
    rnd = final_round(run)
    if not rnd:
        return []
    answered_values = {a["value"] for a in rnd["beliefdb"].get("answered_claims") or []}
    out = []
    for f in rnd["beliefdb"].get("facts", []):
        if not (f["relevant"] and f["validity"] in CURRENT):
            continue
        structured = bool(f["retrieved_as_active"])
        anyform = (structured or bool(f["shown_as_unresolved_conflict"]) or bool(f.get("shown_raw"))
                   or (f.get("rule") in answered_values))
        out.append({"structured": structured, "any": anyform})
    return out


def calibration_points(runs: Iterable[dict[str, Any]]) -> list[tuple[float, int]]:
    return [(float(b["confidence"]), 1 if b["truth"] else 0)
            for run in runs for b in presented(run) if b["truth"] is not None and b.get("confidence") is not None]


def calibration(points: list[tuple[float, int]]) -> dict[str, Any]:
    if not points:
        return {"n": 0, "brier": None, "ece": None, "bins": []}
    brier = sum((c - y) ** 2 for c, y in points) / len(points)
    bins, ece = [], 0.0
    for lo, hi in BINS:
        inside = [(c, y) for c, y in points if lo <= c < hi]
        if not inside:
            continue
        conf, acc = sum(c for c, _ in inside) / len(inside), sum(y for _, y in inside) / len(inside)
        ece += len(inside) / len(points) * abs(conf - acc)
        bins.append({"range": [lo, min(hi, 1.0)], "n": len(inside), "mean_confidence": round(conf, 4), "accuracy": round(acc, 4)})
    return {"n": len(points), "brier": round(brier, 4), "ece": round(ece, 4), "bins": bins}


def scope_stats(run: dict[str, Any]) -> dict[str, int]:
    """Distractor (other-system) statements correctly kept out of the belief store, and relevant
    statements wrongly kept out. Only meaningful when the condition parses scope (analysis recorded)."""
    stats = {"distractors": 0, "distractors_excluded": 0, "relevant": 0, "relevant_excluded": 0}
    for h in run.get("history", []):
        status = (h.get("analysis") or {}).get("status")
        if status is None:
            continue
        if h.get("validity") == "distractor":
            stats["distractors"] += 1
            stats["distractors_excluded"] += status == "out_of_scope"
        elif h.get("relevant"):
            stats["relevant"] += 1
            stats["relevant_excluded"] += status == "out_of_scope"
    return stats


def summarize(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Per-condition belief metrics over completed runs (final round)."""
    runs = [r for r in runs if r.get("status") == "complete" and final_round(r)]
    true_n = sum(precision_counts(r)[0] for r in runs)
    det_n = sum(precision_counts(r)[1] for r in runs)
    flags = [f for r in runs for f in coverage_flags(r)]
    scope = {k: sum(scope_stats(r)[k] for r in runs) for k in ("distractors", "distractors_excluded", "relevant", "relevant_excluded")}
    return {
        "runs": len(runs),
        "precision": true_n / det_n if det_n else None, "beliefs_determinate": det_n,
        "beliefs_per_run": det_n / len(runs) if runs else None,
        "coverage_structured": sum(f["structured"] for f in flags) / len(flags) if flags else None,
        "coverage_any": sum(f["any"] for f in flags) / len(flags) if flags else None, "facts": len(flags),
        "calibration": calibration(calibration_points(runs)),
        "scope": scope,
    }
