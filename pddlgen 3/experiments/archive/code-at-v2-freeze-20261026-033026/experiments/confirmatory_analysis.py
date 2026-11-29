"""Confirmatory analysis: BeliefDB vs. transcript memory (pre-registered in
experiments/confirmatory_preregistration.md). Every number is recomputed from the raw
run files <exp>/<scenario>/<condition>/run<N>.json; nothing is read from earlier reports.

    python experiments/confirmatory_analysis.py --experiment-id <id> [--label pilot]

Unit of analysis: one independent run (fresh workspace and BeliefDB entity). Runs in the
two conditions are independent samples -- run k of BeliefDB shares nothing with run k of
the transcript -- so all tests are unpaired.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_experiment as m  # noqa: E402
from experiment_report import write_atomic  # noqa: E402

HYPOTHESES = [  # (id, scenario, role, expected direction of BeliefDB - transcript)
    ("H1", "S6-conflicting-timestamps", "primary", "+"),
    ("H2", "S12-long-history", "secondary", "-"),
    ("H3", "S9-ambiguous-history", "secondary", "-"),
]
ALPHA = 0.05
MIN_RELEVANT_DIFF = 0.15   # smallest difference in mean target accuracy treated as practically relevant
PERMUTATIONS, BOOTSTRAP, SEED = 100_000, 20_000, 20261025


def load(exp_dir: Path, scenario: str, condition: str) -> list[dict]:
    return sorted((json.load(open(f)) for f in glob.glob(str(exp_dir / scenario / condition / "run*.json"))
                   if not f.endswith(".audit.json")), key=lambda r: r["run"])


def scores(runs: list[dict]) -> tuple[np.ndarray, dict]:
    """Final-round target accuracy per run under the pre-registered rules: completed runs
    score their final round; generation failures score 0; runs lost to infrastructure
    failures are excluded (counted)."""
    values, info = [], {"complete": 0, "generation_failures": 0, "excluded_infrastructure": 0, "running": 0}
    for run in runs:
        if run["status"] == "running":
            info["running"] += 1
            continue
        value = m.final_target(run)
        if value is None:
            info["excluded_infrastructure"] += 1
            continue
        info["complete" if run["status"] == "complete" else "generation_failures"] += 1
        values.append(value)
    return np.array(values, dtype=float), info


def permutation_p(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> float:
    """Two-sided Monte Carlo permutation test on the difference in means (unpaired)."""
    pooled = np.concatenate([a, b])
    observed = abs(a.mean() - b.mean())
    hits = 0
    for start in range(0, PERMUTATIONS, 10_000):
        k = min(10_000, PERMUTATIONS - start)
        idx = rng.permuted(np.tile(np.arange(len(pooled)), (k, 1)), axis=1)
        perm = pooled[idx]
        hits += int((np.abs(perm[:, :len(a)].mean(1) - perm[:, len(a):].mean(1)) >= observed - 1e-12).sum())
    return (hits + 1) / (PERMUTATIONS + 1)


def cliffs_delta(a: np.ndarray, b: np.ndarray) -> float:
    """P(BeliefDB run > transcript run) - P(<): -1..1, robust to the discrete scores."""
    diff = a[:, None] - b[None, :]
    return float((diff > 1e-12).mean() - (diff < -1e-12).mean())


def bootstrap_ci(a: np.ndarray, b: np.ndarray, stat, rng: np.random.Generator) -> tuple[float, float]:
    ia = rng.integers(0, len(a), size=(BOOTSTRAP, len(a)))
    ib = rng.integers(0, len(b), size=(BOOTSTRAP, len(b)))
    values = np.array([stat(a[x], b[y]) for x, y in zip(ia, ib)])
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    ordered = sorted(pvalues.items(), key=lambda kv: kv[1])
    adjusted, running = {}, 0.0
    for rank, (key, p) in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p))
        adjusted[key] = running
    return adjusted


def stratified_p(groups: list[tuple[np.ndarray, np.ndarray]], rng: np.random.Generator) -> tuple[float, float]:
    """Scenario-aware pooled test: labels are permuted within each scenario; statistic =
    run-weighted mean of the per-scenario differences in means."""
    weights = np.array([len(a) + len(b) for a, b in groups], dtype=float)
    def stat(pairs):
        return float(np.dot(weights, [x.mean() - y.mean() for x, y in pairs]) / weights.sum())
    observed = stat(groups)
    hits = 0
    for _ in range(20_000):
        shuffled = []
        for a, b in groups:
            pooled = rng.permutation(np.concatenate([a, b]))
            shuffled.append((pooled[:len(a)], pooled[len(a):]))
        hits += abs(stat(shuffled)) >= abs(observed) - 1e-12
    return observed, (hits + 1) / 20_001


def mechanism(runs: list[dict]) -> dict:
    rounds = [x for r in runs if r["status"] == "complete" for x in r["rounds"]]
    bdb = [x["beliefdb"] for x in rounds if "beliefdb" in x]
    first = [r["rounds"][0]["beliefdb"] for r in runs if r["status"] == "complete" and "beliefdb" in r["rounds"][0]]
    oracle = [o for b in bdb for o in b["oracle"]]
    return {
        "questions_per_run": len(oracle) / max(1, len(first)),
        "conflict_questions": sum(o["question_key"].startswith("conflict") for o in oracle),
        "answers_truthful_determinate": sum(o["truthful"] != "3" for o in oracle),
        "distractor_or_irrelevant_in_prompt_r1": sum(f["retrieved_as_active"] for b in first for f in b["facts"]
                                                     if not f["relevant"]),
        "stale_in_prompt_r1": sum(f["retrieved_as_active"] for b in first for f in b["facts"]
                                  if f["validity"] in ("outdated", "conflict-false")),
        "relevant_statements_with_no_claims": sum(1 for r in runs for h in r.get("history", [])
                                                  if h["relevant"] and not h["claims"]),
    }


def cost(runs: list[dict]) -> dict:
    rounds = [x for r in runs if r["status"] == "complete" for x in r["rounds"]]
    return {
        "s_per_round": float(np.mean([x["latency_s"] for x in rounds])) if rounds else None,
        "gemini_calls_per_round": float(np.mean([x["usage"]["calls"] for x in rounds])) if rounds else None,
        "tokens_per_round": float(np.mean([x["usage"]["prompt_tokens"] + x["usage"]["output_tokens"]
                                           for x in rounds])) if rounds else None,
        "history_ingest_calls_per_run": float(np.mean([r.get("seed", {}).get("calls", 0) for r in runs
                                                       if r["status"] == "complete"])) if runs else None,
    }


def analyze(exp_dir: Path) -> dict:
    rng = np.random.default_rng(SEED)
    out = {"experiment": exp_dir.name, "hypotheses": {}, "exploratory": {}}
    raw_p, groups = {}, []
    for hid, scenario, role, expected in HYPOTHESES:
        a_runs, b_runs = load(exp_dir, scenario, "beliefdb"), load(exp_dir, scenario, "transcript")
        a, a_info = scores(a_runs)
        b, b_info = scores(b_runs)
        if len(a) < 2 or len(b) < 2:
            out["hypotheses"][hid] = {"scenario": scenario, "role": role, "insufficient": True,
                                      "beliefdb": a_info, "transcript": b_info}
            continue
        diff = float(a.mean() - b.mean())
        p = permutation_p(a, b, rng)
        raw_p[hid] = p
        groups.append((a, b))
        out["hypotheses"][hid] = {
            "scenario": scenario, "role": role, "expected_sign": expected,
            "beliefdb": {**a_info, "n": len(a), "mean": float(a.mean()), "sd": float(a.std(ddof=1)),
                         "scores": a.round(3).tolist()},
            "transcript": {**b_info, "n": len(b), "mean": float(b.mean()), "sd": float(b.std(ddof=1)),
                           "scores": b.round(3).tolist()},
            "diff": diff, "diff_ci95": bootstrap_ci(a, b, lambda x, y: x.mean() - y.mean(), rng),
            "cliffs_delta": cliffs_delta(a, b), "cliffs_ci95": bootstrap_ci(a, b, cliffs_delta, rng),
            "p": p,
            "mechanism": {"beliefdb": mechanism(a_runs)},
            "cost": {"beliefdb": cost(a_runs), "transcript": cost(b_runs)},
            "per_round": {cond: [float(np.mean([r["rounds"][k]["target_accuracy"] for r in runs
                                                 if r["status"] == "complete" and len(r["rounds"]) > k]))
                                  for k in range(max((len(r["rounds"]) for r in runs), default=0))]
                          for cond, runs in (("beliefdb", a_runs), ("transcript", b_runs))},
        }
    secondary = {h: raw_p[h] for h in ("H2", "H3") if h in raw_p}
    adjusted = {**({"H1": raw_p["H1"]} if "H1" in raw_p else {}), **holm(secondary)}
    for hid, result in out["hypotheses"].items():
        if result.get("insufficient"):
            continue
        result["p_adjusted"] = adjusted[hid]
        significant = adjusted[hid] < ALPHA
        relevant = abs(result["diff"]) >= MIN_RELEVANT_DIFF
        ci_excludes_zero = result["diff_ci95"][0] > 0 or result["diff_ci95"][1] < 0
        winner = "BeliefDB" if result["diff"] > 0 else "transcript"
        if significant and relevant and ci_excludes_zero:
            result["decision"] = f"{winner} wins (confirmed)"
        elif significant:
            result["decision"] = f"significant but not practically relevant / CI includes 0 -> inconclusive"
        else:
            result["decision"] = "inconclusive (not significant)"
    if groups:
        pooled_diff, pooled_p = stratified_p(groups, rng)
        out["exploratory"]["stratified_pooled"] = {"diff": pooled_diff, "p": pooled_p,
                                                   "note": "directions differ by scenario; exploratory only"}
    return out


def fmt(x, d=2):
    return "—" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def render(result: dict, label: str) -> str:
    L = [f"# Confirmatory analysis — {result['experiment']} ({label})", "",
         "| H | scenario | role | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ (BeliefDB − transcript) [95% CI] | "
         "Cliff's δ [95% CI] | p | p (Holm) | decision |", "|---|---|---|---|---|---|---|---|---|---|"]
    for hid, r in result["hypotheses"].items():
        if r.get("insufficient"):
            L.append(f"| {hid} | {r['scenario']} | {r['role']} | insufficient data | | | | | | |")
            continue
        a, b = r["beliefdb"], r["transcript"]
        L.append(f"| {hid} | {r['scenario']} | {r['role']} | {fmt(a['mean'])} ± {fmt(a['sd'])} ({a['n']}) | "
                 f"{fmt(b['mean'])} ± {fmt(b['sd'])} ({b['n']}) | {r['diff']:+.2f} [{r['diff_ci95'][0]:+.2f}, "
                 f"{r['diff_ci95'][1]:+.2f}] | {r['cliffs_delta']:+.2f} [{r['cliffs_ci95'][0]:+.2f}, "
                 f"{r['cliffs_ci95'][1]:+.2f}] | {r['p']:.4f} | {r['p_adjusted']:.4f} | {r['decision']} |")
    L += ["", "Excluded/failed runs: " + "; ".join(
        f"{hid} BeliefDB gen.fail {r['beliefdb'].get('generation_failures', 0)}, excluded {r['beliefdb'].get('excluded_infrastructure', 0)}"
        f" / transcript gen.fail {r['transcript'].get('generation_failures', 0)}, excluded {r['transcript'].get('excluded_infrastructure', 0)}"
        for hid, r in result["hypotheses"].items() if not r.get("insufficient")), ""]
    if "stratified_pooled" in result["exploratory"]:
        s = result["exploratory"]["stratified_pooled"]
        L += [f"*Exploratory:* stratified (scenario-aware) pooled Δ = {s['diff']:+.3f}, p = {s['p']:.4f} "
              "(directions differ by scenario, so not a confirmatory test).", ""]
    L += ["## Per round (mean target accuracy)", ""]
    for hid, r in result["hypotheses"].items():
        if not r.get("insufficient"):
            L.append(f"- {hid} {r['scenario']}: BeliefDB {[round(v, 2) for v in r['per_round']['beliefdb']]}, "
                     f"transcript {[round(v, 2) for v in r['per_round']['transcript']]}")
    L += ["", "## Mechanism (BeliefDB) and cost", ""]
    for hid, r in result["hypotheses"].items():
        if not r.get("insufficient"):
            L.append(f"- {hid}: {json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in r['mechanism']['beliefdb'].items()})}")
            L.append(f"  - cost: BeliefDB {json.dumps({k: round(v, 1) for k, v in r['cost']['beliefdb'].items() if v is not None})}; "
                     f"transcript {json.dumps({k: round(v, 1) for k, v in r['cost']['transcript'].items() if v is not None})}")
    return "\n".join(L) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--experiment-id", required=True)
    p.add_argument("--label", default="confirmatory")
    args = p.parse_args()
    exp_dir = ROOT / "experiments" / "results" / args.experiment_id
    result = analyze(exp_dir)
    write_atomic(exp_dir / f"{args.label}_analysis.json", json.dumps(result, indent=2))
    text = render(result, args.label)
    write_atomic(exp_dir / f"{args.label}_analysis.md", text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
