"""Pre-registered analysis of the BeliefDB v2 confirmatory experiment.

Reads the hypotheses, margins and decision rules from the frozen pre-registration file
(experiments/v2_preregistration.json) and the per-run result files of one experiment directory.
Planning accuracy and belief-quality metrics are reported separately.

Usage:  python experiments/analysis_v2.py <experiment id> [--prereg experiments/v2_preregistration.json]
Writes: experiments/results/<experiment id>/analysis_v2.{json,md}
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
import belief_metrics as bm  # noqa: E402
from confirmatory_analysis import bootstrap_ci, cliffs_delta, holm, load, permutation_p, scores, stratified_p  # noqa: E402
from experiment_report import write_atomic  # noqa: E402


def all13(runs: list[dict]) -> np.ndarray:
    """Final-round accuracy over every held-out problem (complete runs only)."""
    out = []
    for r in runs:
        if r["status"] == "complete" and r["rounds"]:
            h = r["rounds"][-1]["heldout"]
            out.append(sum(v["match"] for v in h.values()) / len(h))
    return np.array(out, dtype=float)


def control(runs: list[dict]) -> np.ndarray:
    return np.array([r["rounds"][-1]["control_accuracy"] for r in runs
                     if r["status"] == "complete" and r["rounds"] and r["rounds"][-1]["control_accuracy"] is not None])


def mean_ci(x: np.ndarray, rng, n=20_000) -> tuple[float | None, float | None, float | None]:
    if len(x) == 0:
        return None, None, None
    idx = rng.integers(0, len(x), size=(n, len(x)))
    means = x[idx].mean(1)
    return float(x.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def compare(a: np.ndarray, b: np.ndarray, rng) -> dict:
    if len(a) < 2 or len(b) < 2:
        return {"n": [len(a), len(b)], "diff": None}
    lo, hi = bootstrap_ci(a, b, lambda x, y: x.mean() - y.mean(), rng)
    return {"n": [len(a), len(b)], "mean": [float(a.mean()), float(b.mean())], "diff": float(a.mean() - b.mean()),
            "ci95": [lo, hi], "p": permutation_p(a, b, rng), "cliffs_delta": cliffs_delta(a, b)}


def run_precision(runs: list[dict]) -> np.ndarray:
    vals = []
    for r in runs:
        t, n = bm.precision_counts(r)
        if n:
            vals.append(t / n)
    return np.array(vals, dtype=float)


def belief_section(exp_dir: Path, scenarios: list[str], conditions: list[str], rng) -> dict:
    out = {}
    for c in conditions:
        runs = [r for s in scenarios for r in load(exp_dir, s, c)]
        summary = bm.summarize(runs)
        prec = run_precision([r for r in runs if r["status"] == "complete"])
        summary["precision_run_mean_ci"] = mean_ci(prec, rng)
        out[c] = summary
    return out


def analyze(exp_dir: Path, prereg: dict) -> dict:
    rng = np.random.default_rng(prereg["seed"])
    rule = prereg["decision_rule"]
    result: dict = {"experiment": exp_dir.name, "prereg": prereg["id"], "superiority": [], "non_inferiority": [],
                    "secondary": [], "descriptive": {}, "exclusions": {}}
    conditions = prereg["conditions"]
    scen_ids = sorted({s for h in prereg["superiority"] + prereg["non_inferiority"] + prereg["secondary"]
                       for s in ([h["scenario"]] if isinstance(h["scenario"], str) else h["scenario"])})
    data, infos = {}, {}
    for s in scen_ids:
        for c in conditions:
            runs = load(exp_dir, s, c)
            data[(s, c)], infos[f"{s}|{c}"] = scores(runs), None
            values, info = data[(s, c)]
            infos[f"{s}|{c}"] = info
            m, lo, hi = mean_ci(values, rng)
            result["descriptive"][f"{s}|{c}"] = {
                "n": len(values), "target_mean": m, "target_ci95": [lo, hi],
                "target_sd": float(values.std(ddof=1)) if len(values) > 1 else None,
                "control_mean": float(control(runs).mean()) if len(control(runs)) else None,
                "all13_mean": float(all13(runs).mean()) if len(all13(runs)) else None,
            }
    result["exclusions"] = infos

    def values(s, c):
        return data[(s, c)][0]

    # Primary family: superiority, Holm-adjusted across the family.
    raw = {}
    for h in prereg["superiority"]:
        cmp = compare(values(h["scenario"], h["treatment"]), values(h["scenario"], h["control"]), rng)
        result["superiority"].append({**h, **cmp})
        if cmp.get("p") is not None:
            raw[h["id"]] = cmp["p"]
    adj = holm(raw)
    for row in result["superiority"]:
        row["p_holm"] = adj.get(row["id"])
        row["supported"] = bool(
            row.get("diff") is not None and row["p_holm"] is not None and row["p_holm"] < rule["alpha"]
            and row["diff"] >= rule["min_relevant_diff"] and row["ci95"][0] > 0)

    # Non-inferiority: lower 95% bootstrap bound of (treatment - control) above -margin.
    for h in prereg["non_inferiority"]:
        cmp = compare(values(h["scenario"], h["treatment"]), values(h["scenario"], h["control"]), rng)
        cmp["non_inferior"] = bool(cmp.get("diff") is not None and cmp["ci95"][0] > -prereg["non_inferiority_margin"])
        result["non_inferiority"].append({**h, **cmp})

    # Secondary family (Holm within the family), reported as secondary evidence only.
    raw = {}
    for h in prereg["secondary"]:
        cmp = compare(values(h["scenario"], h["treatment"]), values(h["scenario"], h["control"]), rng)
        result["secondary"].append({**h, **cmp})
        if cmp.get("p") is not None:
            raw[h["id"]] = cmp["p"]
    adj = holm(raw)
    for row in result["secondary"]:
        row["p_holm"] = adj.get(row["id"])

    # Pooled, scenario-stratified test over the primary scenarios (secondary/descriptive).
    pooled = prereg.get("pooled")
    if pooled:
        groups = [(values(s, pooled["treatment"]), values(s, pooled["control"])) for s in pooled["scenarios"]]
        groups = [(a, b) for a, b in groups if len(a) and len(b)]
        if groups:
            diff, p = stratified_p(groups, rng)
            result["pooled"] = {**pooled, "weighted_diff": diff, "p": p}

    # Belief quality (BeliefDB conditions only), pooled over scenarios with history.
    belief_conditions = [c for c in conditions if c != "transcript"]
    result["belief_quality"] = belief_section(exp_dir, prereg["belief_scenarios"], belief_conditions, rng)
    t = [run_precision([r for s in prereg["belief_scenarios"] for r in load(exp_dir, s, c) if r["status"] == "complete"])
         for c in prereg["belief_comparison"]]
    if all(len(x) > 1 for x in t):
        result["belief_precision_comparison"] = {"conditions": prereg["belief_comparison"], **compare(t[0], t[1], rng)}
    return result


def f(x, d=2):
    return "—" if x is None else (f"{x:+.{d}f}" if isinstance(x, float) and x < 0 else f"{x:.{d}f}")


def render(r: dict, prereg: dict) -> str:
    L = [f"# BeliefDB v2 confirmatory analysis ({r['experiment']})", "",
         f"Pre-registration: `{prereg['id']}`. Primary outcome: final-round held-out target accuracy "
         f"(`{prereg.get('heldout_dir', 'Heldout')}`). Decision rule (superiority): Holm-adjusted permutation p < {prereg['decision_rule']['alpha']}, "
         f"difference ≥ {prereg['decision_rule']['min_relevant_diff']}, and 95% bootstrap CI above 0. "
         f"Non-inferiority margin: {prereg['non_inferiority_margin']}.", "",
         "## Primary: superiority", "",
         "| id | scenario | comparison | n | means | Δ | 95% CI | p | p (Holm) | Cliff's δ | supported |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for h in r["superiority"]:
        if h.get("diff") is None:
            L.append(f"| {h['id']} | {h['scenario']} | {h['treatment']} vs {h['control']} | {h['n']} | — | — | — | — | — | — | no data |")
            continue
        L.append(f"| {h['id']} | {h['scenario']} | {h['treatment']} vs {h['control']} | {h['n'][0]}/{h['n'][1]} | "
                 f"{h['mean'][0]:.2f} / {h['mean'][1]:.2f} | {h['diff']:+.2f} | [{h['ci95'][0]:+.2f}, {h['ci95'][1]:+.2f}] | "
                 f"{h['p']:.4f} | {h['p_holm']:.4f} | {h['cliffs_delta']:+.2f} | {'**yes**' if h['supported'] else 'no'} |")
    L += ["", "## Primary: non-inferiority (controls)", "",
          "| id | scenario | comparison | n | means | Δ | 95% CI | non-inferior |", "|---|---|---|---|---|---|---|---|"]
    for h in r["non_inferiority"]:
        if h.get("diff") is None:
            L.append(f"| {h['id']} | {h['scenario']} | {h['treatment']} vs {h['control']} | — | — | — | — | no data |")
            continue
        L.append(f"| {h['id']} | {h['scenario']} | {h['treatment']} vs {h['control']} | {h['n'][0]}/{h['n'][1]} | "
                 f"{h['mean'][0]:.2f} / {h['mean'][1]:.2f} | {h['diff']:+.2f} | [{h['ci95'][0]:+.2f}, {h['ci95'][1]:+.2f}] | "
                 f"{'**yes**' if h['non_inferior'] else 'no'} |")
    L += ["", "## Secondary comparisons (Holm within the secondary family; not confirmatory)", "",
          "| id | scenario | comparison | n | means | Δ | 95% CI | p | p (Holm) |", "|---|---|---|---|---|---|---|---|---|"]
    for h in r["secondary"]:
        if h.get("diff") is None:
            continue
        L.append(f"| {h['id']} | {h['scenario']} | {h['treatment']} vs {h['control']} | {h['n'][0]}/{h['n'][1]} | "
                 f"{h['mean'][0]:.2f} / {h['mean'][1]:.2f} | {h['diff']:+.2f} | [{h['ci95'][0]:+.2f}, {h['ci95'][1]:+.2f}] | "
                 f"{h['p']:.4f} | {h['p_holm']:.4f} |")
    if r.get("pooled"):
        p = r["pooled"]
        L += ["", f"Pooled (scenario-stratified) {p['treatment']} − {p['control']} over {', '.join(p['scenarios'])}: "
                  f"weighted Δ {p['weighted_diff']:+.3f}, permutation p {p['p']:.4f} (secondary)."]
    L += ["", "## Planning accuracy by scenario and condition (final round)", "",
          "| scenario | condition | n | target (95% CI) | sd | control | all 13 |", "|---|---|---|---|---|---|---|"]
    for key, d in r["descriptive"].items():
        s, c = key.split("|")
        ci = d["target_ci95"]
        L.append(f"| {s} | {c} | {d['n']} | {f(d['target_mean'])} [{f(ci[0])}, {f(ci[1])}] | {f(d['target_sd'])} | "
                 f"{f(d['control_mean'])} | {f(d['all13_mean'])} |")
    L += ["", "## Belief quality (BeliefDB conditions; pooled over scenarios with history; final round)", "",
          "| condition | runs | precision | run-mean precision (95% CI) | beliefs/run | coverage structured | coverage any | Brier | ECE | distractors excluded | relevant wrongly excluded |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c, b in r["belief_quality"].items():
        pm = b["precision_run_mean_ci"]
        sc = b["scope"]
        L.append(f"| {c} | {b['runs']} | {f(b['precision'], 3)} | {f(pm[0], 3)} [{f(pm[1], 3)}, {f(pm[2], 3)}] | "
                 f"{f(b['beliefs_per_run'], 1)} | {f(b['coverage_structured'])} | {f(b['coverage_any'])} | "
                 f"{f(b['calibration']['brier'], 3)} | {f(b['calibration']['ece'], 3)} | "
                 f"{sc['distractors_excluded']}/{sc['distractors']} | {sc['relevant_excluded']}/{sc['relevant']} |")
    if r.get("belief_precision_comparison"):
        b = r["belief_precision_comparison"]
        L += ["", f"Run-level precision {b['conditions'][0]} − {b['conditions'][1]}: Δ {b['diff']:+.3f}, "
                  f"95% CI [{b['ci95'][0]:+.3f}, {b['ci95'][1]:+.3f}], permutation p {b['p']:.4f} (secondary)."]
    L += ["", "## Reliability (confidence bins → observed accuracy)", ""]
    for c, b in r["belief_quality"].items():
        L.append(f"- {c}: " + "; ".join(f"[{x['range'][0]:.1f}, {x['range'][1]:.1f}) n={x['n']} conf {x['mean_confidence']:.2f} → acc {x['accuracy']:.2f}"
                                        for x in b["calibration"]["bins"]))
    L += ["", "## Exclusions", "", "| cell | complete | generation failures (scored 0) | infrastructure (excluded) | still running |",
          "|---|---|---|---|---|"]
    for key, i in r["exclusions"].items():
        L.append(f"| {key} | {i['complete']} | {i['generation_failures']} | {i['excluded_infrastructure']} | {i['running']} |")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment")
    ap.add_argument("--prereg", default=str(ROOT / "experiments" / "v2_preregistration.json"))
    a = ap.parse_args()
    prereg = json.loads(Path(a.prereg).read_text(encoding="utf-8"))
    exp_dir = ROOT / "experiments" / "results" / a.experiment
    result = analyze(exp_dir, prereg)
    write_atomic(exp_dir / "analysis_v2.json", json.dumps(result, indent=2, default=float))
    write_atomic(exp_dir / "analysis_v2.md", render(result, prereg))
    print(f"Wrote {exp_dir / 'analysis_v2.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
