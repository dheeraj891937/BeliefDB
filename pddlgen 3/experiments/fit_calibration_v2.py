"""Fits the frozen per-category confidence table of BeliefDB v2 from DEVELOPMENT runs only.

Every round's presented beliefs are used (the table applies in every round, and by the final round most
history beliefs have already been verified). Category of a presented belief: 'unclear' / 'in_scope' for beliefs taken from earlier statements (by the
scope the extractor gave the statement they came from), 'grounded' for beliefs the user confirmed or
clarified in dialogue. The fitted value is the empirical share of determinate beliefs that are true,
shrunk towards 0.5 with one pseudo-observation per side (Laplace) and kept within [0.50, 0.99].
A category with fewer than MIN_N determinate beliefs keeps its default.
Usage: python experiments/fit_calibration_v2.py <dev results dir name> ...  (writes belief_calibration_v2.json)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import belief_metrics as bm  # noqa: E402
import belief_v2  # noqa: E402

MIN_N = 15


def category(run, belief):
    if belief["origin"] == "dialogue" or belief.get("grounded"):
        return "grounded"
    triple = [belief["subject"], belief["relation"], belief["value"]]
    for h in run["history"]:
        if any(c[:3] == triple for c in h.get("claims", [])):
            return "unclear" if (h.get("analysis") or {}).get("scope") == "unclear" else "in_scope"
    return "in_scope"


def main():
    counts = {"in_scope": [0, 0], "unclear": [0, 0], "grounded": [0, 0]}
    for name in sys.argv[1:]:
        for p in sorted((ROOT / "experiments" / "results" / name).glob("*/*/run*.json")):
            if p.name.endswith(".audit.json"):
                continue
            run = json.loads(p.read_text("utf-8"))
            # The table is applied by the v2 pipeline, so it is fit on v2 runs only (v1 keeps
            # other-system statements as beliefs, which would bias the in-scope category).
            if run["status"] != "complete" or not run["condition"].startswith("beliefdb-v2"):
                continue
            shown = [b for rnd in run["rounds"] if rnd.get("beliefdb")
                     for b in rnd["beliefdb"].get("presented_beliefs") or [] if b["origin"] in ("history", "dialogue")]
            for b in shown:
                if b["truth"] is not None:
                    c = counts[category(run, b)]
                    c[0] += 1 if b["truth"] else 0
                    c[1] += 1
    fitted = dict(belief_v2.DEFAULT_CALIBRATION)
    for cat, (true_n, n) in counts.items():
        if n >= MIN_N:
            value = min(0.99, max(0.50, (true_n + 1) / (n + 2)))
            targets = ("verified", "clarified") if cat == "grounded" else (cat,)
            for t in targets:
                fitted[t] = round(value, 3)
    out = {"confidence": fitted, "counts": {k: {"true": v[0], "n": v[1]} for k, v in counts.items()},
           "fit_on": sys.argv[1:], "note": "development data only; frozen before the confirmatory run"}
    (ROOT / "experiments" / "belief_calibration_v2.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
