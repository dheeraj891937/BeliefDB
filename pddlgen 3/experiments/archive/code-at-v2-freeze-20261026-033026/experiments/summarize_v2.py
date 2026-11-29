"""Descriptive summary of a v2 experiment directory: planning accuracy and belief metrics per
scenario x condition. Usage: python experiments/summarize_v2.py <results dir name> [condition ...]"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import belief_metrics as bm  # noqa: E402


def load(exp_dir: Path):
    return [json.loads(p.read_text("utf-8")) for p in sorted(exp_dir.glob("*/*/run*.json"))
            if not p.name.endswith(".audit.json")]


def planning(run, key="target_accuracy"):
    if run["status"] == "complete" and run["rounds"]:
        return run["rounds"][-1][key]
    return None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def f(x, p=2):
    return "—" if x is None else f"{x:.{p}f}"


def main():
    exp_dir = ROOT / "experiments" / "results" / sys.argv[1]
    only = set(sys.argv[2:])
    runs = load(exp_dir)
    scenarios = sorted({r["scenario"] for r in runs})
    conditions = sorted({r["condition"] for r in runs if not only or r["condition"] in only})
    print(f"{'scenario':24} {'condition':22} {'n':>3} {'fail':>4} {'target':>7} {'sd':>5} {'ctrl':>5} {'prec':>5} {'covS':>5} {'covA':>5} {'ECE':>5} {'q/run':>5}")
    for s in scenarios:
        for c in conditions:
            rs = [r for r in runs if r["scenario"] == s and r["condition"] == c]
            if not rs:
                continue
            done = [r for r in rs if r["status"] == "complete"]
            tg = [planning(r) for r in done]
            sd = statistics.stdev(tg) if len(tg) > 1 else 0.0
            m = bm.summarize(done) if c != "transcript" else {}
            qs = mean([sum(len(rd["beliefdb"]["questions"]) for rd in r["rounds"] if rd.get("beliefdb")) for r in done]) if m else None
            print(f"{s:24} {c:22} {len(done):3} {len(rs) - len(done):4} {f(mean(tg)):>7} {f(sd):>5} "
                  f"{f(mean([planning(r, 'control_accuracy') for r in done])):>5} "
                  f"{f(m.get('precision')):>5} {f(m.get('coverage_structured')):>5} {f(m.get('coverage_any')):>5} "
                  f"{f((m.get('calibration') or {}).get('ece')):>5} {f(qs, 1):>5}")


if __name__ == "__main__":
    main()
