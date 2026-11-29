"""Sample-size justification for the confirmatory BeliefDB-vs-transcript experiment.

Pilot data: experiments/results/benefit-full (5 independent runs per condition). For each
hypothesis, each condition's final-round target accuracy is modelled as a categorical
distribution over the score values observed in either condition, with a Dirichlet(+0.5)
(Jeffreys) posterior, so that 5 pilot runs are not treated as exact (e.g. BeliefDB's 5/5
in S6). Each simulated experiment draws category probabilities from the posterior, then n
runs per condition, and applies the planned analysis: a two-sided permutation test on the
difference in means (unpaired, Monte Carlo). Power is averaged over the posterior
("assurance"), which is more conservative than plugging in the point estimates.

    python experiments/confirmatory_power.py
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_experiment as m  # noqa: E402

PILOT = ROOT / "experiments" / "results" / "benefit-full"
HYPOTHESES = {  # scenario -> alpha used for the power calculation
    "S6-conflicting-timestamps": 0.05,    # H1, primary
    "S12-long-history": 0.025,            # H2, secondary (Holm, worst case alpha/2)
    "S9-ambiguous-history": 0.025,        # H3, secondary (Holm, worst case alpha/2)
}
SIZES = (5, 10, 15, 20, 25, 30, 40)
SIMS, PERMS = 2000, 2000


def pilot_scores(scenario: str, condition: str) -> list[float]:
    runs = [json.load(open(f)) for f in glob.glob(str(PILOT / scenario / condition / "run*.json"))
            if not f.endswith(".audit.json")]
    return [s for s in (m.final_target(r) for r in runs) if s is not None]


def perm_pvalues(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Two-sided Monte Carlo permutation p-values for many experiments at once.
    a, b: (sims, n) arrays."""
    sims, n = a.shape
    pooled = np.concatenate([a, b], axis=1)
    observed = np.abs(a.mean(1) - b.mean(1))
    exceed = np.zeros(sims)
    for _ in range(PERMS):
        idx = rng.permuted(np.tile(np.arange(2 * n), (sims, 1)), axis=1)
        shuffled = np.take_along_axis(pooled, idx, axis=1)
        diff = np.abs(shuffled[:, :n].mean(1) - shuffled[:, n:].mean(1))
        exceed += diff >= observed - 1e-12
    return (exceed + 1) / (PERMS + 1)


def assurance(bdb: list[float], tr: list[float], n: int, alpha: float, rng: np.random.Generator) -> float:
    support = np.array(sorted(set(bdb) | set(tr)))
    def posterior(scores):
        counts = np.array([sum(abs(s - v) < 1e-9 for s in scores) for v in support], dtype=float)
        return rng.dirichlet(counts + 0.5, size=SIMS)
    pa, pb = posterior(bdb), posterior(tr)
    a = np.stack([rng.choice(support, size=n, p=p) for p in pa])
    b = np.stack([rng.choice(support, size=n, p=p) for p in pb])
    return float((perm_pvalues(a, b, rng) < alpha).mean())


def main() -> None:
    rng = np.random.default_rng(20261025)
    for scenario, alpha in HYPOTHESES.items():
        bdb, tr = pilot_scores(scenario, "beliefdb"), pilot_scores(scenario, "transcript")
        print(f"{scenario}: pilot BeliefDB {bdb} (mean {np.mean(bdb):.2f}), transcript {tr} (mean {np.mean(tr):.2f}), "
              f"alpha {alpha}")
        row = [f"n={n}: {assurance(bdb, tr, n, alpha, rng):.2f}" for n in SIZES]
        print("   assurance (posterior-averaged power): " + ", ".join(row))


if __name__ == "__main__":
    main()
