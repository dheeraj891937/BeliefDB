"""Sample-size simulation for the v2 confirmatory experiment, from DEVELOPMENT results only.

For each planned comparison, per-run final-round target accuracies of the development analogue cells are
resampled (bootstrap) to n runs per arm, and the pre-registered decision rule is applied:
  superiority      permutation p < alpha / k (Bonferroni bound of Holm over k primary tests), Δ >= 0.15,
                   bootstrap 95% CI above 0;
  non-inferiority  bootstrap 95% CI lower bound > -margin.
Development cells have only ~6 runs, so these estimates are optimistic about variance; they are used to
choose n, not as evidence.

Usage: python experiments/power_v2.py <plan json>   (see v2_power_plan.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def cell(exp: str, scenario: str, condition: str) -> np.ndarray:
    out = []
    for p in sorted((ROOT / "experiments" / "results" / exp / scenario / condition).glob("run*.json")):
        if p.name.endswith(".audit.json"):
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        if r["status"] == "complete" and r["rounds"]:
            out.append(r["rounds"][-1]["target_accuracy"])
    return np.array(out, dtype=float)


def perm_p(a, b, rng, n=2000):
    pooled = np.concatenate([a, b]); obs = abs(a.mean() - b.mean())
    idx = np.argsort(rng.random((n, len(pooled))), axis=1)
    perm = pooled[idx]
    return (int((np.abs(perm[:, :len(a)].mean(1) - perm[:, len(a):].mean(1)) >= obs - 1e-12).sum()) + 1) / (n + 1)


def ci_low(a, b, rng, n=1000):
    ia = rng.integers(0, len(a), (n, len(a))); ib = rng.integers(0, len(b), (n, len(b)))
    return float(np.percentile(a[ia].mean(1) - b[ib].mean(1), 2.5))


def main() -> int:
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rng = np.random.default_rng(plan.get("seed", 1))
    k = sum(1 for c in plan["comparisons"] if c["kind"] == "superiority")
    alpha = plan["alpha"] / max(1, k)
    print(f"superiority tests: {k}, per-test alpha (Bonferroni bound) {alpha:.4f}; sims {plan['sims']}")
    for c in plan["comparisons"]:
        a = cell(*c["treatment"]); b = cell(*c["control"])
        line = f"{c['id']:4} {c['kind']:15} dev n={len(a)}/{len(b)} means {a.mean():.2f}/{b.mean():.2f} :"
        for n in plan["n"]:
            ok = 0
            for _ in range(plan["sims"]):
                x = rng.choice(a, n); y = rng.choice(b, n)
                if c["kind"] == "superiority":
                    ok += (x.mean() - y.mean() >= plan["min_diff"]) and ci_low(x, y, rng) > 0 and perm_p(x, y, rng) < alpha
                else:
                    ok += ci_low(x, y, rng) > -plan["margin"]
            line += f"  n={n}: {ok / plan['sims']:.2f}"
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
