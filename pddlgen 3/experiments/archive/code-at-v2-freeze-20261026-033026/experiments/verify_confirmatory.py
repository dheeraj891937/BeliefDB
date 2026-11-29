"""Independent verification of the confirmatory experiment (confirm-20261025).

Deliberately does NOT import memory_experiment.py or confirmatory_analysis.py: it re-derives
everything from raw files so that a bug in the original analysis cannot hide here.

  1. Integrity   - run inventory, completeness, per-run isolation, infrastructure/planner errors.
  2. Truth       - expected held-out verdicts re-derived by running Fast Downward on the true model.
  3. Scores      - every run's score recomputed from raw held-out verdicts.
  4. Protocol    - leakage scans of every prompt, 16 selection problems, BeliefDB context present,
                   transcript content matches the scenario history, frozen-file hashes.
  5. Statistics  - tests recomputed with different seeds / implementations; compared with the
                   original analysis; alternative test (Mann-Whitney) as a sensitivity check.

    python experiments/verify_confirmatory.py [--experiment-id confirm-20261025]

Writes <results>/verification/verification.json and verification.md.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / "Domains" / "crane-memory"
HYP = [("H1", "S6-conflicting-timestamps", "primary"), ("H2", "S12-long-history", "secondary"),
       ("H3", "S9-ambiguous-history", "secondary")]
EXPECTED_RUNS = {"S6-conflicting-timestamps": 25, "S12-long-history": 25, "S9-ambiguous-history": 15}
CONDITIONS = ("transcript", "beliefdb")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def planner_verdict(domain: Path, problem: Path) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        done = subprocess.run(
            [sys.executable, str(ROOT / "downward" / "fast-downward.py"), "--plan-file", f"{tmp}/plan",
             str(domain), str(problem.resolve()), "--search", "astar(lmcut())"],
            capture_output=True, text=True, cwd=tmp, timeout=120)
    out = done.stdout + done.stderr
    if "Solution found!" in out:
        return "SOLVED"
    if any(m in out for m in ("Completely explored state space", "Search stopped without finding a solution",
                              "provably unsolvable")):
        return "UNSOLVABLE"
    return "ERROR"


def planner_verdict_text(domain_text: str, problem: Path) -> str:
    """Verdict for a (generated) domain: its name is aligned to the problem's (:domain X), as the
    planner rejects mismatches and the name carries no behaviour."""
    m = re.search(r"\(\s*:domain\s+([^\s()]+)\s*\)", problem.read_text(encoding="utf-8", errors="replace"), re.I)
    if m:
        domain_text = re.sub(r"(\(\s*define\s*\(\s*domain\s+)[^\s()]+", lambda k: k.group(1) + m.group(1),
                             domain_text, count=1, flags=re.I)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "domain.pddl"
        d.write_text(domain_text, encoding="utf-8")
        return planner_verdict(d, problem)


def model_file(ws_run: Path, rnd: int, label: str) -> Path:
    name = {"P1": "Parent1", "P2": "Parent2"}.get(label, label)
    return ws_run / "PDDL" / f"Round{rnd}" / f"{name}.domain.pddl"


def load_runs(exp: Path) -> list[dict]:
    runs = []
    for f in sorted(glob.glob(str(exp / "S*" / "*" / "run*.json"))):
        if f.endswith(".audit.json"):
            continue
        runs.append(json.loads(Path(f).read_text(encoding="utf-8")) | {"_file": f})
    return runs


# ---------------------------------------------------------------- statistics (independent implementation)
def perm_p(a, b, rng, n=200_000):
    pooled = np.concatenate([a, b]); obs = abs(a.mean() - b.mean()); k = len(a); hits = 0; done = 0
    while done < n:
        m = min(20_000, n - done)
        idx = np.argsort(rng.random((m, len(pooled))), axis=1)
        perm = pooled[idx]
        hits += int((np.abs(perm[:, :k].mean(1) - perm[:, k:].mean(1)) >= obs - 1e-12).sum()); done += m
    return (hits + 1) / (n + 1)


def cliff(a, b):
    d = a[:, None] - b[None, :]
    return float((d > 1e-12).mean() - (d < -1e-12).mean())


def boot_ci(a, b, stat, rng, n=20_000):
    vals = [stat(a[rng.integers(0, len(a), len(a))], b[rng.integers(0, len(b), len(b))]) for _ in range(n)]
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def mann_whitney_p(a, b):
    """Two-sided normal-approximation Mann-Whitney U with tie correction."""
    x = np.concatenate([a, b]); order = np.argsort(x, kind="mergesort"); ranks = np.empty(len(x))
    sx = x[order]; i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    n1, n2 = len(a), len(b); u = ranks[:n1].sum() - n1 * (n1 + 1) / 2
    ties = Counter(x.tolist()); t = sum(c ** 3 - c for c in ties.values()); n = n1 + n2
    sd = math.sqrt(n1 * n2 / 12 * ((n + 1) - t / (n * (n - 1))))
    z = (u - n1 * n2 / 2) / sd
    return math.erfc(abs(z) / math.sqrt(2))


def holm(p: dict[str, float]) -> dict[str, float]:
    out, run = {}, 0.0
    for r, (k, v) in enumerate(sorted(p.items(), key=lambda kv: kv[1])):
        run = max(run, min(1.0, (len(p) - r) * v)); out[k] = run
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment-id", default="confirm-20261025")
    args = ap.parse_args()
    exp = ROOT / "experiments" / "results" / args.experiment_id
    ws = ROOT / "experiments" / "workspaces" / args.experiment_id
    out_dir = exp / "verification"; out_dir.mkdir(exist_ok=True)
    spec = json.loads((ROOT / "experiments" / "memory_scenarios.json").read_text(encoding="utf-8"))
    cfg = json.loads((exp / "experiment_config.json").read_text(encoding="utf-8"))
    scen = {s["id"]: s for s in spec["scenarios"]}
    runs = load_runs(exp)
    V: dict = {"experiment": args.experiment_id, "checks": {}}
    problems: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        V["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            problems.append(f"{name}: {detail}")

    # ---- 1 integrity
    cells = Counter((r["scenario"], r["condition"]) for r in runs)
    want = {(s, c): n for s, n in EXPECTED_RUNS.items() for c in CONDITIONS}
    check("run_inventory", dict(cells) == want, f"{len(runs)} runs; cells {dict(cells)}")
    check("all_complete", all(r["status"] == "complete" for r in runs),
          str(Counter(r["status"] for r in runs)))
    check("three_rounds_each", all(len(r["rounds"]) == 3 for r in runs), "")
    check("distinct_entities", len({r["entity_id"] for r in runs}) == len(runs), f"{len({r['entity_id'] for r in runs})} entities")
    check("workspace_per_run", all((ws / r["entity_id"]).is_dir() for r in runs) and len(list(ws.iterdir())) == len(runs),
          f"{len(list(ws.iterdir()))} workspace folders for {len(runs)} runs")
    infra = [r["entity_id"] for r in runs
             if json.loads((ws / r["entity_id"] / "project_data.json").read_text(encoding="utf-8"))
             .get("beliefdb", {}).get("infra_errors")]
    check("no_recorded_infrastructure_errors", not infra, f"{len(infra)} runs with infra_errors")
    planner_err = [(r["scenario"], r["condition"], r["run"]) for r in runs if any(x["invalid_model"] for x in r["rounds"])]
    check("no_planner_errors_on_heldout", not planner_err, f"{len(planner_err)} runs with an invalid model in some round")

    # ---- 2 truth
    heldout_files = sorted((DOMAIN / "Heldout").glob("*.pddl"))
    truth = {f.stem: planner_verdict(DOMAIN / "PDDL" / "True_model.domain.pddl", f) for f in heldout_files}
    check("truth_rederived", all(v in ("SOLVED", "UNSOLVABLE") for v in truth.values()), json.dumps(truth))
    recorded = {k: ("SOLVED" if v else "UNSOLVABLE") for k, v in cfg["heldout_truth"].items()}
    check("truth_matches_experiment_config", truth == recorded, "re-run planner verdicts == recorded truth")
    V["truth"] = truth

    # ---- 3 scores recomputed from raw verdicts
    scores, bad = {}, []
    for r in runs:
        targets = [p for rule in scen[r["scenario"]]["target_rules"] for p in spec["heldout_targets"][rule]]
        if targets != r["target_problems"]:
            bad.append(("targets", r["_file"]))
        last = r["rounds"][-1]
        hits = []
        for p in targets:
            v = last["heldout"][p]
            if v["expected_solvable"] != (truth[p] == "SOLVED"):
                bad.append(("expected", r["_file"], p))
            match = v["status"] in ("SOLVED", "UNSOLVABLE") and (v["status"] == "SOLVED") == (truth[p] == "SOLVED")
            if match != v["match"]:
                bad.append(("match", r["_file"], p))
            hits.append(match)
        s = sum(hits) / len(hits)
        if abs(s - last["target_accuracy"]) > 1e-9:
            bad.append(("score", r["_file"]))
        scores[(r["scenario"], r["condition"], r["run"])] = s
    check("scores_recomputed_from_raw_verdicts", not bad, f"{len(bad)} discrepancies across {len(runs)} runs {bad[:3]}")

    # ---- 4 protocol compliance
    leaks, tc_bad, ctx_bad, hist_bad, damaged = [], [], [], [], []
    held_names = [f.stem for f in heldout_files]
    true_text = (DOMAIN / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
    distinctive = [ln.strip() for ln in true_text.splitlines() if ln.strip().startswith(";;")]
    for r in runs:
        w = ws / r["entity_id"]
        if (w / "Heldout").exists():
            leaks.append(("Heldout folder in workspace", r["entity_id"]))
        if len([f for f in (w / "Testcase").iterdir() if f.suffix.lower() == ".pddl"]) != 16:
            tc_bad.append(r["entity_id"])
        for rnd in range(1, 4):
            ri = json.loads((w / "PDDL" / f"Round{rnd}" / "round_input.json").read_text(encoding="utf-8"))
            blob = json.dumps(ri)
            if any(h in blob for h in held_names) or any(c in blob for c in distinctive):
                leaks.append(("held-out/true-model text in prompt input", r["entity_id"], rnd))
            try:
                acc = json.loads((w / "LOGS" / f"Round{rnd}_accuracy.json").read_text(encoding="utf-8"))
                if len(acc["testcases_evaluated"]) != 16:
                    tc_bad.append((r["entity_id"], rnd))
            except json.JSONDecodeError:
                damaged.append({"entity": r["entity_id"], "round": rnd, "file": f"LOGS/Round{rnd}_accuracy.json"})
            if r["condition"] == "beliefdb":
                if ri["grounded_context"] is None or ri.get("conversation_history"):
                    ctx_bad.append((r["entity_id"], rnd))
            else:
                if ri["grounded_context"] is not None or not ri.get("conversation_history"):
                    ctx_bad.append((r["entity_id"], rnd))
            # attempt logs also contain whole generation responses; scan them too
            for att in (w / "LOGS").glob(f"Round{rnd}_attempt*.json"):
                if any(h in att.read_text(encoding="utf-8") for h in held_names):
                    leaks.append(("held-out name in attempt log", r["entity_id"], rnd))
        if r["condition"] == "transcript":
            sc = scen[r["scenario"]]
            texts = [s["text"] for sess in sc["history"] for s in sess["statements"]]
            ci = json.loads((w / "PDDL" / "Round1" / "round_input.json").read_text(encoding="utf-8"))["conversation_history"]
            if not all(t in ci for t in texts):
                hist_bad.append(r["entity_id"])
    check("no_heldout_or_truth_leakage", not leaks, f"{len(leaks)} findings {leaks[:2]}")
    check("sixteen_selection_problems_everywhere", not tc_bad, f"{len(tc_bad)} deviations")
    check("condition_information_correct", not ctx_bad,
          f"{len(ctx_bad)} rounds with wrong information (beliefdb: BeliefDB context only; transcript: history only)")
    check("transcript_contains_full_history", not hist_bad, f"{len(hist_bad)} runs")

    prereg = (ROOT / "experiments" / "confirmatory_preregistration.md").read_text(encoding="utf-8")
    pins = re.findall(r"\| ([\w./\-]+(?: \(spec v2\))?) \| ([0-9a-f]{16}) \|", prereg)
    changed = []
    for name, h in pins:
        name = name.replace(" (spec v2)", "")
        p = ROOT.parent / "BeliefDB" / "build" / "libs" / "beliefdb-1.0-SNAPSHOT.jar" if name.startswith("BeliefDB") else ROOT / name
        if sha(p)[:16] != h:
            changed.append(name)
    check("frozen_files_unchanged", not changed and len(pins) == 14, f"{len(pins)} pinned files, changed: {changed}")
    V["prereg_sha256"] = sha(ROOT / "experiments" / "confirmatory_preregistration.md")

    # ---- 4b re-evaluate every run's FINAL selected model on the held-out set from its PDDL file
    from concurrent.futures import ThreadPoolExecutor
    jobs = []
    for r in runs:
        label = r["rounds"][-1]["selected_model"]
        text = model_file(ws / r["entity_id"], 3, label).read_text(encoding="utf-8")
        for p in heldout_files:
            jobs.append((r, p.stem, text, p))
    with ThreadPoolExecutor(max_workers=16) as pool:
        verdicts = list(pool.map(lambda j: planner_verdict_text(j[2], j[3]), jobs))
    reeval_bad, reeval_score = [], defaultdict(dict)
    for (r, name, _, _), v in zip(jobs, verdicts):
        rec = r["rounds"][-1]["heldout"][name]["status"]
        if v != rec:
            reeval_bad.append((r["scenario"], r["condition"], r["run"], name, rec, v))
        reeval_score[(r["scenario"], r["condition"], r["run"])][name] = v
    recomputed = {}
    for r in runs:
        k = (r["scenario"], r["condition"], r["run"])
        t = r["target_problems"]
        recomputed[k] = sum((reeval_score[k][p] == truth[p]) for p in t) / len(t)
    score_diff = [k for k in scores if abs(scores[k] - recomputed[k]) > 1e-9]
    check("final_models_reevaluated_from_pddl", not reeval_bad and not score_diff,
          f"{len(jobs)} planner runs ({len(runs)} runs x 13 held-out); verdict disagreements: {len(reeval_bad)}; "
          f"runs whose score differs: {len(score_diff)} {reeval_bad[:2]}")

    # ---- 4c runs with reboot-damaged logs: redo round-3 model selection from scratch
    redo = []
    for d in damaged:
        run = next(r for r in runs if r["entity_id"] == d["entity"])
        w = ws / run["entity_id"]
        probs = sorted(f for f in (w / "Testcase").iterdir() if f.suffix.lower() == ".pddl")
        true_w = (w / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
        exp_v = {pr.stem: planner_verdict_text(true_w, pr) for pr in probs}
        assert all(v in ("SOLVED", "UNSOLVABLE") for v in exp_v.values()), exp_v
        labels = sorted(["C1", "C2", "C3", "C4", "C5", "C6", "P1", "P2"])
        jobs2 = [(lab, pr) for lab in labels for pr in probs]
        texts = {lab: model_file(w, 3, lab).read_text(encoding="utf-8") for lab in labels}
        with ThreadPoolExecutor(max_workers=16) as pool:
            vs = list(pool.map(lambda j: planner_verdict_text(texts[j[0]], j[1]), jobs2))
        count = Counter()
        for (lab, pr), v in zip(jobs2, vs):
            count[lab] += v == exp_v[pr.stem]
        first = max(labels, key=lambda lab: (count[lab], lab))   # same rule as select_parents
        rec = run["rounds"][2]
        redo.append({"entity": d["entity"], "recorded_selected": rec["selected_model"], "recomputed_selected": first,
                     "recorded_selection_accuracy": rec["selection_accuracy"], "recomputed_selection_accuracy": count[first],
                     "ok": first == rec["selected_model"] and count[first] == rec["selection_accuracy"]})
    V["damaged_logs"] = damaged
    V["damaged_runs_reselection"] = redo
    dam_runs = sorted({d["entity"] for d in damaged})
    check("reboot_damaged_runs_reverified", all(x["ok"] for x in redo) and len(redo) == len(dam_runs),
          f"{len(dam_runs)} runs lost round-3 log files ({len(damaged)} accuracy logs); round-3 selection recomputed from the PDDL "
          f"files and matches the recorded choice in {sum(x['ok'] for x in redo)}/{len(redo)}")

    # ---- 5 statistics
    rng = np.random.default_rng(777)  # different seed from the original analysis
    orig = json.loads((exp / "confirmatory_analysis.json").read_text(encoding="utf-8"))["hypotheses"]
    stats, raw_p = {}, {}
    for hid, s, role in HYP:
        a = np.array([scores[(s, "beliefdb", i)] for i in sorted({r["run"] for r in runs if r["scenario"] == s and r["condition"] == "beliefdb"})])
        b = np.array([scores[(s, "transcript", i)] for i in sorted({r["run"] for r in runs if r["scenario"] == s and r["condition"] == "transcript"})])
        p = perm_p(a, b, rng); raw_p[hid] = p
        stats[hid] = {"scenario": s, "n_beliefdb": len(a), "n_transcript": len(b), "mean_beliefdb": a.mean(), "sd_beliefdb": a.std(ddof=1),
                      "mean_transcript": b.mean(), "sd_transcript": b.std(ddof=1), "diff": a.mean() - b.mean(),
                      "diff_ci95": boot_ci(a, b, lambda x, y: x.mean() - y.mean(), rng), "cliffs_delta": cliff(a, b),
                      "cliffs_ci95": boot_ci(a, b, cliff, rng), "p_perm": p, "p_mannwhitney": mann_whitney_p(a, b),
                      "perfect_rate_beliefdb": float((a >= 0.999).mean()), "perfect_rate_transcript": float((b >= 0.999).mean())}
    adj = {"H1": raw_p["H1"], **holm({k: raw_p[k] for k in ("H2", "H3")})}
    for hid, st in stats.items():
        st["p_adjusted"] = adj[hid]
        sig, rel = adj[hid] < 0.05, abs(st["diff"]) >= 0.15
        excl0 = st["diff_ci95"][0] > 0 or st["diff_ci95"][1] < 0
        st["decision"] = (("BeliefDB" if st["diff"] > 0 else "transcript") + " wins (confirmed)") if sig and rel and excl0 else "inconclusive"
        o = orig[hid]
        st["max_abs_diff_vs_original"] = max(abs(st["mean_beliefdb"] - o["beliefdb"]["mean"]), abs(st["mean_transcript"] - o["transcript"]["mean"]),
                                             abs(st["diff"] - o["diff"]), abs(st["cliffs_delta"] - o["cliffs_delta"]))
        st["decision_matches_original"] = st["decision"] == o["decision"]
        st["p_within_mc_error_of_original"] = abs(st["p_perm"] - o["p"]) < 0.005
    check("statistics_reproduce_original", all(s["max_abs_diff_vs_original"] < 1e-9 and s["decision_matches_original"]
                                                and s["p_within_mc_error_of_original"] for s in stats.values()),
          "means, effect sizes, decisions identical; p-values agree within Monte-Carlo error")
    # design check: the two conditions' runs are independent -> unpaired. Verify nothing is shared across conditions.
    shared = set(r["entity_id"] for r in runs if r["condition"] == "beliefdb") & set(r["entity_id"] for r in runs if r["condition"] == "transcript")
    check("conditions_independent_samples", not shared, "no workspace/entity shared between conditions; unpaired test is the right design")
    V["statistics"] = {k: {kk: (list(vv) if isinstance(vv, tuple) else (float(vv) if isinstance(vv, (np.floating, float)) else vv)) for kk, vv in v.items()}
                       for k, v in stats.items()}
    V["all_checks_passed"] = not problems
    V["problems"] = problems
    (out_dir / "verification.json").write_text(json.dumps(V, indent=2, default=float), encoding="utf-8")

    L = [f"# Independent verification — {args.experiment_id}", "",
         "Re-derived from raw files, the planner and the spec; shares no code with the original analysis.", "",
         "| check | result | detail |", "|---|---|---|"]
    for k, c in V["checks"].items():
        L.append(f"| {k} | {'PASS' if c['ok'] else '**FAIL**'} | {c['detail'][:150]} |")
    L += ["", "## Recomputed statistics (different seed, 200k permutations; Mann-Whitney as sensitivity check)", "",
          "| H | scenario | BeliefDB mean ± sd (n) | transcript mean ± sd (n) | Δ [95% CI] | Cliff's δ [95% CI] | p (perm) | p (Holm) | p (Mann-Whitney) | perfect runs B / T | decision |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for hid, st in stats.items():
        L.append(f"| {hid} | {st['scenario']} | {st['mean_beliefdb']:.2f} ± {st['sd_beliefdb']:.2f} ({st['n_beliefdb']}) | "
                 f"{st['mean_transcript']:.2f} ± {st['sd_transcript']:.2f} ({st['n_transcript']}) | {st['diff']:+.2f} "
                 f"[{st['diff_ci95'][0]:+.2f}, {st['diff_ci95'][1]:+.2f}] | {st['cliffs_delta']:+.2f} [{st['cliffs_ci95'][0]:+.2f}, "
                 f"{st['cliffs_ci95'][1]:+.2f}] | {st['p_perm']:.4f} | {st['p_adjusted']:.4f} | {st['p_mannwhitney']:.4f} | "
                 f"{st['perfect_rate_beliefdb']:.0%} / {st['perfect_rate_transcript']:.0%} | {st['decision']} |")
    L += ["", f"**All checks passed: {V['all_checks_passed']}**" + ("" if V["all_checks_passed"] else f" — problems: {problems}")]
    (out_dir / "verification.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0 if V["all_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
