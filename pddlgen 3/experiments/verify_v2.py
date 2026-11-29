"""Independent verification of the BeliefDB v2 confirmatory experiment.

Does NOT import memory_experiment.py, belief_metrics.py or analysis_v2.py: it re-derives the checks from
raw files, the planner, the frozen spec and the freeze manifest (helpers come from verify_confirmatory.py,
which is itself independent of the experiment code).

  1. Integrity    run inventory vs the pre-registered sample sizes, completeness, isolation.
  2. Truth        expected held-out verdicts re-derived with Fast Downward on the true model.
  3. Scores       every run's score recomputed from raw verdicts, then from the final model's PDDL.
  4. Protocol     no held-out/true-model text in any prompt input or attempt log; 16 selection problems;
                  each condition received only its own memory; v2 behaviour present only in v2 runs;
                  frozen files unchanged since the freeze.
  5. Statistics   primary tests recomputed (different seed, Mann-Whitney sensitivity) and compared with
                  analysis_v2.json.

    python experiments/verify_v2.py <experiment id>
Writes <results>/verification_v2/verification.{json,md}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from verify_confirmatory import boot_ci, cliff, holm, mann_whitney_p, model_file, perm_p, planner_verdict, planner_verdict_text  # noqa: E402

DOMAIN = ROOT / "Domains" / "crane-memory"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment")
    ap.add_argument("--prereg", default=str(ROOT / "experiments" / "v2_preregistration.json"))
    ap.add_argument("--manifest", default=str(ROOT / "experiments" / "v2_freeze_manifest.json"))
    a = ap.parse_args()
    exp = ROOT / "experiments" / "results" / a.experiment
    ws = ROOT / "experiments" / "workspaces" / a.experiment
    prereg = json.loads(Path(a.prereg).read_text(encoding="utf-8"))
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    spec_path = ROOT / prereg["spec"]
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    cfg = json.loads((exp / "experiment_config.json").read_text(encoding="utf-8"))
    scen = {s["id"]: s for s in spec["scenarios"]}
    heldout_dir = DOMAIN / spec["heldout_dir"]
    runs = [json.loads(p.read_text(encoding="utf-8")) | {"_file": str(p)}
            for p in sorted(exp.glob("*/*/run*.json")) if not p.name.endswith(".audit.json")]
    V: dict = {"experiment": a.experiment, "checks": {}}
    problems: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        V["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            problems.append(f"{name}: {detail}")

    # ---- 1 integrity
    cells = Counter((r["scenario"], r["condition"]) for r in runs)
    want = {(s, c): n for s, per_condition in prereg["runs_per_cell"].items() for c, n in per_condition.items()}
    check("run_inventory", dict(cells) == want, f"{len(runs)} runs; missing/extra cells: "
          f"{ {k: (cells.get(k, 0), v) for k, v in want.items() if cells.get(k, 0) != v} }")
    status = Counter(r["status"] for r in runs)
    check("all_complete", status.get("complete", 0) == len(runs), str(dict(status)))
    complete = [r for r in runs if r["status"] == "complete"]
    check("three_rounds_each", all(len(r["rounds"]) == 3 for r in complete), "")
    check("distinct_entities", len({r["entity_id"] for r in runs}) == len(runs), f"{len({r['entity_id'] for r in runs})} entities")
    check("spec_is_the_frozen_confirmatory_spec", cfg["spec_sha256"] == sha(spec_path) == manifest["files"][prereg["spec"]],
          f"experiment_config spec hash {cfg['spec_sha256'][:16]}")

    # ---- 2 truth
    files = sorted(heldout_dir.glob("*.pddl"))
    truth = {f.stem: planner_verdict(DOMAIN / "PDDL" / "True_model.domain.pddl", f) for f in files}
    recorded = {k: ("SOLVED" if v else "UNSOLVABLE") for k, v in cfg["heldout_truth"].items()}
    check("truth_rederived_and_matches", truth == recorded and len(truth) == 13, json.dumps(truth))

    # ---- 3 scores from raw verdicts and from the final PDDL
    scores, bad = {}, []
    for r in complete:
        targets = [p for rule in scen[r["scenario"]]["target_rules"] for p in spec["heldout_targets"][rule]]
        if targets != r["target_problems"]:
            bad.append(("targets", r["_file"]))
        last = r["rounds"][-1]
        hits = [last["heldout"][p]["status"] == truth[p] for p in targets]
        s = sum(hits) / len(hits)
        if abs(s - last["target_accuracy"]) > 1e-9:
            bad.append(("score", r["_file"]))
        scores[(r["scenario"], r["condition"], r["run"])] = s
    check("scores_recomputed_from_raw_verdicts", not bad, f"{len(bad)} discrepancies {bad[:3]}")

    jobs = []
    for r in complete:
        text = model_file(ws / r["entity_id"], 3, r["rounds"][-1]["selected_model"]).read_text(encoding="utf-8")
        jobs += [(r, f, text) for f in files]
    with ThreadPoolExecutor(max_workers=12) as pool:
        verdicts = list(pool.map(lambda j: planner_verdict_text(j[2], j[1]), jobs))
    reeval = defaultdict(dict)
    disagree = []
    for (r, f, _), v in zip(jobs, verdicts):
        reeval[(r["scenario"], r["condition"], r["run"])][f.stem] = v
        if v != r["rounds"][-1]["heldout"][f.stem]["status"]:
            disagree.append((r["scenario"], r["condition"], r["run"], f.stem))
    diff = [k for k in scores if abs(scores[k] - sum(reeval[k][p] == truth[p] for p in
                                                       next(r for r in complete if (r["scenario"], r["condition"], r["run"]) == k)["target_problems"])
                                     / len(next(r for r in complete if (r["scenario"], r["condition"], r["run"]) == k)["target_problems"])) > 1e-9]
    check("final_models_reevaluated_from_pddl", not disagree and not diff,
          f"{len(jobs)} planner runs; verdict disagreements {len(disagree)} {disagree[:2]}; score differences {len(diff)}")

    # ---- 4 protocol
    names = [f.stem for f in files] + [f.stem for f in (DOMAIN / "HeldoutDev").glob("*.pddl")]
    true_text = (DOMAIN / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
    distinctive = [ln.strip() for ln in true_text.splitlines() if ln.strip().startswith(";;")]
    leaks, tc_bad, ctx_bad, hist_bad, v2_bad = [], [], [], [], []
    for r in complete:
        w = ws / r["entity_id"]
        for d in ("Heldout", "HeldoutDev", "HeldoutConfirm"):
            if (w / d).exists():
                leaks.append((d, r["entity_id"]))
        if len([f for f in (w / "Testcase").iterdir() if f.suffix.lower() == ".pddl"]) != 16:
            tc_bad.append(r["entity_id"])
        for rnd in (1, 2, 3):
            ri_text = (w / "PDDL" / f"Round{rnd}" / "round_input.json").read_text(encoding="utf-8")
            ri = json.loads(ri_text)
            if any(f'"{n}' in ri_text or f" {n}" in ri_text for n in names) or any(c in ri_text for c in distinctive):
                leaks.append(("prompt input", r["entity_id"], rnd))
            for att in (w / "LOGS").glob(f"Round{rnd}_attempt*.json"):
                t = att.read_text(encoding="utf-8")
                if any(f'"{n}' in t for n in names):
                    leaks.append(("attempt log", r["entity_id"], rnd))
            if r["condition"] == "transcript":
                if ri["grounded_context"] is not None or (scen[r["scenario"]]["history"] and not ri.get("conversation_history")):
                    ctx_bad.append((r["entity_id"], rnd))
            elif ri["grounded_context"] is None or ri.get("conversation_history"):
                ctx_bad.append((r["entity_id"], rnd))
            if rnd == 1 and r["condition"] != "transcript":
                has_v2_field = "unstructuredStatements" in (ri["grounded_context"] or {})
                if has_v2_field != (r["condition"] == "beliefdb-v2"):
                    v2_bad.append((r["entity_id"], "unstructuredStatements"))
        if r["condition"] == "transcript":
            texts = [s["text"] for sess in scen[r["scenario"]]["history"] for s in sess["statements"]]
            ci = json.loads((w / "PDDL" / "Round1" / "round_input.json").read_text(encoding="utf-8"))["conversation_history"] or ""
            if not all(t in ci for t in texts):
                hist_bad.append(r["entity_id"])
        if r["condition"] != "transcript" and r["history"]:
            analysed = all((h.get("analysis") or {}).get("status") for h in r["history"])
            if analysed != (r["condition"] == "beliefdb-v2"):
                v2_bad.append((r["entity_id"], "scope analysis"))
    check("no_heldout_or_truth_leakage", not leaks, f"{len(leaks)} findings {leaks[:2]}")
    check("sixteen_selection_problems_everywhere", not tc_bad, f"{len(tc_bad)} deviations")
    check("condition_information_correct", not ctx_bad, f"{len(ctx_bad)} rounds with the wrong memory")
    check("transcript_contains_full_history", not hist_bad, f"{len(hist_bad)} runs")
    check("v2_behaviour_only_in_v2_runs", not v2_bad, f"{len(v2_bad)} runs {v2_bad[:3]}")
    changed = [n for n, h in manifest["files"].items()
               if sha((ROOT.parent / n) if n.startswith("BeliefDB/") else (ROOT / n)) != h]
    check("frozen_files_unchanged", not changed, f"{len(manifest['files'])} pinned files; changed: {changed}")

    # ---- 5 statistics
    rng = np.random.default_rng(4242)
    orig = json.loads((exp / "analysis_v2.json").read_text(encoding="utf-8"))
    orig_rows = {h["id"]: h for h in orig["superiority"]}
    stats, raw = {}, {}

    def vals(s, c):
        return np.array([scores[k] for k in sorted(scores) if k[0] == s and k[1] == c])

    for h in prereg["superiority"]:
        x, y = vals(h["scenario"], h["treatment"]), vals(h["scenario"], h["control"])
        if len(x) < 2 or len(y) < 2:
            continue
        p = perm_p(x, y, rng)
        raw[h["id"]] = p
        stats[h["id"]] = {"scenario": h["scenario"], "n": [len(x), len(y)], "mean": [float(x.mean()), float(y.mean())],
                          "diff": float(x.mean() - y.mean()), "ci95": boot_ci(x, y, lambda u, v: u.mean() - v.mean(), rng),
                          "cliffs_delta": cliff(x, y), "p_perm": p, "p_mannwhitney": mann_whitney_p(x, y)}
    adj = holm(raw)
    rule = prereg["decision_rule"]
    for hid, st in stats.items():
        st["p_holm"] = adj[hid]
        st["supported"] = bool(adj[hid] < rule["alpha"] and st["diff"] >= rule["min_relevant_diff"] and st["ci95"][0] > 0)
        o = orig_rows[hid]
        st["matches_analysis"] = (abs(st["diff"] - o["diff"]) < 1e-9 and st["supported"] == o["supported"]
                                  and abs(st["p_perm"] - o["p"]) < 0.01)
    check("primary_statistics_reproduce_analysis", all(s["matches_analysis"] for s in stats.values()) and len(stats) == len(prereg["superiority"]),
          "means and decisions identical, permutation p within Monte-Carlo error")
    V["statistics"] = stats
    V["all_checks_passed"] = not problems
    V["problems"] = problems
    out = exp / "verification_v2"
    out.mkdir(exist_ok=True)
    (out / "verification.json").write_text(json.dumps(V, indent=2, default=float), encoding="utf-8")
    L = [f"# Independent verification — {a.experiment}", "", "| check | result | detail |", "|---|---|---|"]
    L += [f"| {k} | {'PASS' if c['ok'] else '**FAIL**'} | {c['detail'][:160]} |" for k, c in V["checks"].items()]
    L += ["", "## Recomputed primary statistics (seed 4242; Mann-Whitney as sensitivity check)", "",
          "| H | scenario | n | means | Δ [95% CI] | Cliff's δ | p perm | p Holm | p MW | supported |", "|---|---|---|---|---|---|---|---|---|---|"]
    for hid, st in stats.items():
        L.append(f"| {hid} | {st['scenario']} | {st['n'][0]}/{st['n'][1]} | {st['mean'][0]:.2f} / {st['mean'][1]:.2f} | "
                 f"{st['diff']:+.2f} [{st['ci95'][0]:+.2f}, {st['ci95'][1]:+.2f}] | {st['cliffs_delta']:+.2f} | {st['p_perm']:.4f} | "
                 f"{st['p_holm']:.4f} | {st['p_mannwhitney']:.4f} | {'yes' if st['supported'] else 'no'} |")
    L += ["", f"**All checks passed: {V['all_checks_passed']}**" + ("" if V["all_checks_passed"] else f" — problems: {problems}")]
    (out / "verification.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0 if V["all_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
