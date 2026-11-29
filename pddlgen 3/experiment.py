"""Controlled experiment: PDDLGen with vs. without BeliefDB.

Wraps the existing pipeline (main.run_round and friends) -- generation and
evaluation logic are untouched. For every run it creates an isolated workspace
under experiments/workspaces/, copies the true model, test cases and description
from the source domain (the source domain itself is never modified), then drives
rounds without any manual input.

Both conditions get the same initial description and the same feedback sequence.
BeliefDB-only extras: belief ingestion (AGENT_WORLD from the selected model's PDDL,
HUMAN_MODEL from description/feedback in the same vocabulary), divergence scan,
clarification questions (answered by a simulated human), grounded context in the prompt.

Examples:
    python experiment.py --runs 5 --rounds 10
    python experiment.py --runs 1 --rounds 2 --conditions beliefdb
    python experiment.py --experiment-id exp1 --analyze-only
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import statistics
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from experiment_report import compare, fmt, mean, pct, quiet, say, table, write_atomic

ROOT = Path(__file__).resolve().parent
EXPERIMENTS_DIR = ROOT / "experiments"
CONDITIONS = {"baseline": False, "beliefdb": True}


# --------------------------------------------------------------------------
# Recording of BeliefDB interactions (filled by the wrappers below)
# --------------------------------------------------------------------------
class RoundRecorder:
    def __init__(self) -> None:
        self.project: dict[str, Any] | None = None  # current run's project (for the oracle)
        self.reset()

    def reset(self) -> None:
        self.detected: list[Any] = []
        self.context_calls: list[dict[str, Any]] = []
        self.clarifications: list[dict[str, Any]] = []
        self.asked: list[dict[str, Any]] = []
        self.errors: list[str] = []

    def snapshot(self) -> dict[str, Any]:
        before = self.context_calls[0] if self.context_calls else {}
        after = self.context_calls[-1] if self.context_calls else {}
        return {
            "divergences_detected": self.detected,
            "open_divergences_before_clarification": before.get("openDivergences", []),
            "open_divergences_after_clarification": after.get("openDivergences", []),
            "clarifications": self.clarifications,
            # Every question put to the simulated human, answered or not.
            "questions_asked": len(self.asked),
            "questions": self.asked,
            "errors": self.errors,
        }


RECORDER = RoundRecorder()


def install_wrappers(args: argparse.Namespace, true_model_text: str, scripted_answers: list[str]) -> None:
    """Monkeypatch the interactive/recording seams in main.py -- no pipeline logic changes."""
    import beliefdb_client
    import main as pipeline
    from beliefdb_client import BeliefDbGroundingProvider, BeliefDbUnavailableError
    from interfaces import ClarificationQuestion

    original_scan = beliefdb_client.scan

    def recording_scan(entity_id: str) -> list[dict[str, Any]]:
        findings = original_scan(entity_id)
        RECORDER.detected = findings
        return findings

    beliefdb_client.scan = recording_scan

    class RecordingProvider(BeliefDbGroundingProvider):
        def get_context(self, entity_id: str) -> dict[str, Any]:
            try:
                context = super().get_context(entity_id)
            except BeliefDbUnavailableError as exc:
                RECORDER.errors.append(str(exc))
                raise
            RECORDER.context_calls.append(context)
            return context

    answer_counter = {"n": 0}
    from ground_truth_oracle import GroundTruthOracle

    def model_context() -> tuple[str | None, dict[str, str]]:
        """The generated model the question is about (never the true model)."""
        state = (RECORDER.project or {}).get("beliefdb", {})
        path = state.get("selected_model_file")
        text = Path(path).read_text(encoding="utf-8") if path and Path(path).exists() else None
        return text, dict(state.get("alignment") or {})

    oracle = GroundTruthOracle(true_model_text, model_context)

    class SimulatedResponder:
        """ClarificationResponder standing in for the terminal user. In oracle mode it
        answers deterministically from the true PDDL (ground_truth_oracle) -- no LLM
        call, so the true model never reaches Gemini."""

        def answer(self, question: ClarificationQuestion) -> str:
            text = question.question + "\n" + "\n".join(question.options)
            answer = ""
            if args.answer_mode == "oracle":
                answer = oracle.answer(question)
            elif args.answer_mode == "scripted" and scripted_answers:
                answer = scripted_answers[answer_counter["n"] % len(scripted_answers)]
                answer_counter["n"] += 1
            print(f"\n[BeliefDB {question.act_type}] {text}\n[simulated human] {answer or '(no answer)'}")
            return answer

    class RecordingDialogue(pipeline.GroundingDialogue):
        def generate(self, entity_id: str, divergences: list[dict[str, Any]], conflicts=None):
            outcomes = super().generate(entity_id, divergences, conflicts)
            RECORDER.asked.extend(self.asked)
            RECORDER.clarifications.extend(
                {
                    "act_id": o.act_id,
                    "question": o.question,
                    "answer": o.answer,
                    "outcome": o.outcome,
                    "corrected_relation": o.corrected_relation,
                    "corrected_value": o.corrected_value,
                    "auto_resolved": o.auto_resolved,
                    "kind": o.kind,
                }
                for o in outcomes
            )
            return outcomes

    pipeline.BeliefDbGroundingProvider = RecordingProvider
    pipeline.GroundingDialogue = RecordingDialogue
    pipeline.CLARIFICATION_RESPONDER = SimulatedResponder()
    # describe_accuracy would prompt "View the matched plan steps?" interactively.
    pipeline.describe_accuracy = lambda accuracy: None


# --------------------------------------------------------------------------
# One run
# --------------------------------------------------------------------------
def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _setup_workspace(source_root: Path, workspace_root: Path, description: str) -> None:
    if workspace_root.exists():
        shutil.rmtree(workspace_root)  # only ever our own experiment workspace
    (workspace_root / "PDDL").mkdir(parents=True)
    shutil.copy2(source_root / "PDDL" / "True_model.domain.pddl", workspace_root / "PDDL" / "True_model.domain.pddl")
    shutil.copytree(source_root / "Testcase", workspace_root / "Testcase")
    (workspace_root / "description.txt").write_text(description.strip() + "\n", encoding="utf-8")


def run_one(
    *,
    exp_id: str,
    condition: str,
    run_index: int,
    attempt: int,
    args: argparse.Namespace,
    description: str,
    feedback: list[str],
    result_path: Path,
) -> dict[str, Any]:
    import config
    import main as pipeline
    from belief_parser import GeminiBeliefParser
    from gemini_client import make_client
    from storage import initialize_project

    config.BELIEFDB_ENABLED = CONDITIONS[condition]
    slug = f"{exp_id}-{condition}-run{run_index}" + (f"-a{attempt}" if attempt > 1 else "")
    config.DOMAINS_DIR = EXPERIMENTS_DIR / "workspaces" / exp_id
    paths = config.for_domain(slug)

    source = config.ROOT / "Domains" / config.slugify_domain_name(args.domain)
    _setup_workspace(source, paths.root, description)
    pipeline.ensure_seed_files(paths)

    result: dict[str, Any] = {
        "experiment_id": exp_id,
        "condition": condition,
        "beliefdb_enabled": CONDITIONS[condition],
        "run": run_index,
        "attempt": attempt,
        "status": "running",
        "domain_slug": paths.name,
        "workspace": paths.root.relative_to(ROOT).as_posix(),
        "rounds_requested": args.rounds,
        "description": description,
        "started_unix": time.time(),
        "rounds": [],
    }
    _write_json(result_path, result)
    exp_dir = result_path.parent.parent
    log_file = exp_dir / "logs" / f"{condition}-run{run_index}.log"
    result["detail_log"] = str(log_file.relative_to(ROOT))

    try:
        with quiet(log_file):  # full pipeline output goes to the detail log, not the terminal
            project = initialize_project(paths, description)
            RECORDER.project = project
            # Mirrors main.load_or_create_project (no-op without BeliefDB).
            pipeline.record_human_statement(
                paths, project, GeminiBeliefParser(make_client()), description, source_label="description",
            )

            parents: list[tuple[str, str]] = []
            pending_feedback = ""
            for round_number in range(1, args.rounds + 1):
                RECORDER.reset()
                started = time.time()
                project, accuracy = pipeline.run_round(paths, project, description, parents, pending_feedback)
                if not accuracy:
                    raise RuntimeError(f"Round {round_number}: accuracy could not be computed; cannot select parents.")

                candidates = accuracy["candidates"]
                scores = {label: data["match_count"] for label, data in sorted(candidates.items())}
                total = next(iter(candidates.values()))["total_testcases"]
                round_input = json.loads(
                    (paths.pddl_dir / f"Round{round_number}" / "round_input.json").read_text(encoding="utf-8")
                )
                feedback_after = feedback[round_number - 1] if round_number - 1 < len(feedback) else ""

                record: dict[str, Any] = {
                    "round": round_number,
                    "best_accuracy": max(scores.values()),
                    "total_testcases": total,
                    "candidate_scores": scores,
                    "selected_parents": accuracy["selection"]["chosen"],
                    "combined_match_count": accuracy["selection"]["combined_match_count"],
                    "feedback_used": pending_feedback,
                    "feedback_after_round": feedback_after,
                    "duration_s": round(time.time() - started, 1),
                }
                if CONDITIONS[condition]:
                    from json_utils import load_json
                    events = [e for e in load_json(paths.dialogue_file, []) if e.get("round") == round_number]
                    clar = [e for e in events if e.get("event") == "beliefdb_clarification"]
                    follow = [e for e in events if e.get("event") == "beliefdb_answer_followup"]
                    record["beliefdb"] = {
                        **RECORDER.snapshot(),
                        "answers": sum(1 for e in clar if e.get("outcome") not in ("NO_RESPONSE", "HUMAN_UNSURE")),
                        "belief_updates_verified": sum(1 for e in clar if e.get("belief_update_verified")),
                        "answers_followed_by_model": sum(1 for e in follow if e.get("model_follows_answer")),
                        "answer_followups": len(follow),
                        "grounded_context_used": round_input.get("grounded_context") is not None,
                        "grounded_context": round_input.get("grounded_context"),
                    }
                result["rounds"].append(record)
                _write_json(result_path, result)
                bdb = record.get("beliefdb") or {}
                say(f"  [{condition} run{run_index}] round {round_number}: best {record['best_accuracy']}/{total}"
                    + (f", questions {bdb.get('questions_asked', 0)}, answers {bdb.get('answers', 0)}"
                       if CONDITIONS[condition] else "") + f" ({record['duration_s']:.0f}s)")
                write_summary(exp_dir, args)

                parents = pipeline.next_round_parents(paths, round_number, accuracy)
                pending_feedback = feedback_after
                if round_number < args.rounds:
                    # Mirrors main.main(): feedback also becomes HUMAN_MODEL beliefs (no-op without BeliefDB).
                    pipeline.record_human_statement(
                        paths, project, GeminiBeliefParser(make_client()),
                        pending_feedback, source_label=f"round{round_number}_feedback",
                    )
            result["status"] = "complete"
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()
        say(f"  [{condition} run{run_index}] FAILED: {exc} (details: {log_file})")
    result["finished_unix"] = time.time()
    _write_json(result_path, result)
    return result


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------
def _cummax(values: list[int]) -> list[int]:
    out, best = [], -1
    for v in values:
        best = max(best, v)
        out.append(best)
    return out


def run_metrics(run: dict[str, Any]) -> dict[str, Any]:
    rounds = run["rounds"]
    best = [r["best_accuracy"] for r in rounds]
    total = rounds[0]["total_testcases"] if rounds else 0
    cum = _cummax(best)
    first_round_best = best[0] if best else None
    convergence = next((i + 1 for i, v in enumerate(cum) if v == cum[-1]), None) if cum else None
    perfect = next((i + 1 for i, v in enumerate(best) if total and v == total), None)
    return {
        "run": run["run"],
        "status": run["status"],
        "rounds_completed": len(rounds),
        "total_testcases": total,
        "best_per_round": best,
        "cumulative_best_per_round": cum,
        "mean_candidate_score_per_round": [
            round(statistics.mean(r["candidate_scores"].values()), 2) for r in rounds
        ],
        "best_accuracy": max(best) if best else None,
        "final_accuracy": best[-1] if best else None,
        "improvement": (best[-1] - first_round_best) if best else None,
        "convergence_round": convergence,
        "first_perfect_round": perfect,
        "divergences_detected": sum(len((r.get("beliefdb") or {}).get("divergences_detected") or []) for r in rounds),
        "questions_asked": sum(int((r.get("beliefdb") or {}).get("questions_asked") or 0) for r in rounds),
    }


def _mean(values: list[float]) -> float | None:
    return round(statistics.mean(values), 2) if values else None


def _std(values: list[float]) -> float | None:
    return round(statistics.stdev(values), 2) if len(values) > 1 else (0.0 if values else None)


def analyze(exp_dir: Path, max_rounds: int) -> dict[str, Any]:
    summary: dict[str, Any] = {"experiment_id": exp_dir.name, "conditions": {}}
    for condition in CONDITIONS:
        runs = []
        for path in sorted((exp_dir / condition).glob("run*.json"), key=lambda p: int(p.stem[3:])):
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["rounds"]:
                runs.append(run_metrics(data))
        if not runs:
            continue
        per_round = []
        for r in range(max_rounds):
            best = [m["best_per_round"][r] for m in runs if len(m["best_per_round"]) > r]
            cum = [m["cumulative_best_per_round"][r] for m in runs if len(m["cumulative_best_per_round"]) > r]
            meanc = [m["mean_candidate_score_per_round"][r] for m in runs if len(m["mean_candidate_score_per_round"]) > r]
            if not best:
                break
            per_round.append({
                "round": r + 1, "n_runs": len(best),
                "mean_best_accuracy": _mean(best), "std_best_accuracy": _std(best),
                "mean_cumulative_best": _mean(cum), "mean_candidate_score": _mean(meanc),
            })
        complete = [m for m in runs if m["status"] == "complete"]
        conv = [m["convergence_round"] for m in runs if m["convergence_round"]]
        perf = [m["first_perfect_round"] for m in runs if m["first_perfect_round"]]
        summary["conditions"][condition] = {
            "runs": runs,
            "n_runs": len(runs),
            "n_complete_runs": len(complete),
            "per_round": per_round,
            "mean_best_accuracy": _mean([m["best_accuracy"] for m in runs]),
            "mean_final_accuracy": _mean([m["final_accuracy"] for m in runs]),
            "mean_improvement": _mean([m["improvement"] for m in runs]),
            "mean_convergence_round": _mean(conv),
            "runs_reaching_perfect": len(perf),
            "mean_first_perfect_round": _mean(perf),
            "mean_divergences_detected": _mean([m["divergences_detected"] for m in runs]),
            "mean_questions_asked": _mean([m["questions_asked"] for m in runs]),
        }
    base, bdb = summary["conditions"].get("baseline"), summary["conditions"].get("beliefdb")
    if base and bdb:
        summary["difference_beliefdb_minus_baseline"] = {
            key: (None if base[key] is None or bdb[key] is None else round(bdb[key] - base[key], 2))
            for key in ("mean_best_accuracy", "mean_final_accuracy", "mean_improvement", "mean_convergence_round")
        }
        paired = []
        for rb in base["runs"]:
            match = next((rd for rd in bdb["runs"] if rd["run"] == rb["run"]), None)
            if match and rb["final_accuracy"] is not None and match["final_accuracy"] is not None:
                paired.append(match["final_accuracy"] - rb["final_accuracy"])
        summary["paired_final_accuracy_delta_by_run"] = paired
    return summary


def write_reports(exp_dir: Path, summary: dict[str, Any]) -> None:
    _write_json(exp_dir / "comparison.json", summary)
    conds = summary["conditions"]

    with open(exp_dir / "accuracy_by_round.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["condition", "round", "n_runs", "mean_best_accuracy", "std_best_accuracy",
                         "mean_cumulative_best", "mean_candidate_score"])
        for cond, data in conds.items():
            for row in data["per_round"]:
                writer.writerow([cond, row["round"], row["n_runs"], row["mean_best_accuracy"],
                                 row["std_best_accuracy"], row["mean_cumulative_best"], row["mean_candidate_score"]])

    lines = [f"# PDDLGen with vs. without BeliefDB — {summary['experiment_id']}", ""]
    lines += ["## Summary", "",
              "| Metric | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    for label, key in [("Runs (complete / total)", None), ("Mean best accuracy", "mean_best_accuracy"),
                       ("Mean final accuracy", "mean_final_accuracy"),
                       ("Mean improvement (final − round 1)", "mean_improvement"),
                       ("Mean convergence round", "mean_convergence_round"),
                       ("Runs reaching perfect score", "runs_reaching_perfect"),
                       ("Mean first perfect round", "mean_first_perfect_round"),
                       ("Mean divergences detected per run", "mean_divergences_detected"),
                       ("Mean clarification questions per run", "mean_questions_asked")]:
        cells = [f"{c['n_complete_runs']} / {c['n_runs']}" if key is None else str(c[key]) for c in conds.values()]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "Convergence round = first round whose best-so-far accuracy equals the run's final best-so-far.", ""]
    lines += ["## Mean best accuracy by round (best candidate of that round, out of total test cases)", "",
              "| Round | " + " | ".join(f"{c} (mean ± sd)" for c in conds) + " |", "|---|" + "---|" * len(conds)]
    max_r = max((len(c["per_round"]) for c in conds.values()), default=0)
    for r in range(max_r):
        cells = []
        for c in conds.values():
            row = c["per_round"][r] if r < len(c["per_round"]) else None
            cells.append("—" if row is None else f"{row['mean_best_accuracy']} ± {row['std_best_accuracy']}")
        lines.append(f"| {r + 1} | " + " | ".join(cells) + " |")
    if "difference_beliefdb_minus_baseline" in summary:
        lines += ["", "## BeliefDB minus baseline", "", "```",
                  json.dumps(summary["difference_beliefdb_minus_baseline"], indent=2),
                  "paired final-accuracy delta by run: " + str(summary.get("paired_final_accuracy_delta_by_run")), "```"]
    (exp_dir / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4))
        for cond, data in conds.items():
            xs = [r["round"] for r in data["per_round"]]
            ys = [r["mean_best_accuracy"] for r in data["per_round"]]
            sd = [r["std_best_accuracy"] or 0 for r in data["per_round"]]
            ax.plot(xs, ys, marker="o", label=cond)
            ax.fill_between(xs, [y - s for y, s in zip(ys, sd)], [y + s for y, s in zip(ys, sd)], alpha=0.15)
        ax.set_xlabel("Round")
        ax.set_ylabel("Best accuracy (test cases matched)")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(exp_dir / "accuracy_vs_round.png", dpi=150)
    except ImportError:
        print("matplotlib not installed; skipped accuracy_vs_round.png (CSV/Markdown were written).")



def write_summary(exp_dir: Path, args: argparse.Namespace) -> Path:
    """Human-readable experiment_summary.md, rewritten after every round so it stays
    useful if the run is interrupted. Measured numbers only; interpretation is labelled."""
    summary = analyze(exp_dir, args.rounds)
    conds = summary["conditions"]
    base, bdb = conds.get("baseline"), conds.get("beliefdb")
    runs = {c: [json.loads(p.read_text(encoding="utf-8")) for p in sorted((exp_dir / c).glob("run*.json"))]
            for c in CONDITIONS}
    n = min((d["n_runs"] for d in conds.values()), default=0)
    lines = [f"# Experiment summary — {exp_dir.name}", "",
             f"_Updated {time.strftime('%Y-%m-%d %H:%M:%S')}. Requested: {args.runs} run(s) × {args.rounds} round(s) "
             "per condition. Accuracy = test cases where the best model agrees with the ground truth. Numbers are "
             "measured from the run files; lines marked *Interpretation* are inferences._", ""]
    lines += ["## Overall result", ""]
    lines += table(["condition", "runs done", "mean final accuracy", "mean best accuracy", "runs reaching perfect"],
                   [[c, f"{d['n_complete_runs']}/{d['n_runs']}", d["mean_final_accuracy"], d["mean_best_accuracy"],
                     d["runs_reaching_perfect"]] for c, d in conds.items()])
    lines += ["", "- Final accuracy: " + compare(base and base["mean_final_accuracy"], bdb and bdb["mean_final_accuracy"], n)]
    lines += ["", "## Round-wise progress", ""]
    rows = []
    for r in range(args.rounds):
        row = [r + 1]
        for c in CONDITIONS:
            pr = (conds.get(c) or {}).get("per_round", [])
            cur = pr[r]["mean_best_accuracy"] if r < len(pr) else None
            prev = pr[r - 1]["mean_best_accuracy"] if 0 < r < len(pr) + 1 and r - 1 < len(pr) else None
            cum = pr[r]["mean_cumulative_best"] if r < len(pr) else None
            row += [cur, round(cur - prev, 2) if cur is not None and prev is not None else None,
                    "yes" if cur is not None and cum is not None and cur >= cum else ("no" if cur is not None else None)]
        rows.append(row)
    lines += table(["round", "baseline best", "Δ", "best-so-far kept", "BeliefDB best", "Δ", "best-so-far kept"], rows)
    lines += ["", "## Clarification loop (BeliefDB condition)", ""]
    rounds = [x for r in runs["beliefdb"] for x in r.get("rounds", [])]
    q = sum((x.get("beliefdb") or {}).get("questions_asked", 0) for x in rounds)
    a = sum((x.get("beliefdb") or {}).get("answers", 0) for x in rounds)
    v = sum((x.get("beliefdb") or {}).get("belief_updates_verified", 0) for x in rounds)
    f_ok = sum((x.get("beliefdb") or {}).get("answers_followed_by_model", 0) for x in rounds)
    f_all = sum((x.get("beliefdb") or {}).get("answer_followups", 0) for x in rounds)
    lines += table(["questions asked", "usable answers", "belief updates verified", "later model follows answer"],
                   [[q, a, v, f"{f_ok}/{f_all}"]])
    keys: dict[str, int] = {}
    for x in rounds:
        for item in (x.get("beliefdb") or {}).get("questions", []):
            keys[item["key"]] = keys.get(item["key"], 0) + 1
    lines += ["", "## Key insights", ""]
    insights = []
    for c, rs in runs.items():
        insights += [f"{c} run{r['run']} failed: {r.get('error')}" for r in rs if r.get("status") == "failed"]
    totals = [r["rounds"][0]["total_testcases"] for rs in runs.values() for r in rs if r.get("rounds")]
    if base and bdb and totals and base["mean_final_accuracy"] == bdb["mean_final_accuracy"] == totals[0]:
        insights.append("Both conditions reach the maximum score: this test set cannot show a BeliefDB benefit "
                        "(ceiling effect). See memory_experiment.py for held-out tests that can.")
    if q and not a:
        insights.append("Questions were asked but none got a usable answer.")
    repeated = [k for k, c in keys.items() if c > 2]
    if repeated:
        insights.append("Questions repeated more than twice: " + ", ".join(repeated[:4]))
    lines += [f"- {i}" for i in insights] or ["- none so far"]
    lines += ["", "## Historical-memory tests", "", "Not part of this experiment (single session). "
              "Run `memory_experiment.py` for multi-session scenarios.", "", "## Final verdict", ""]
    if base and bdb:
        lines.append("- Measured: " + compare(base["mean_final_accuracy"], bdb["mean_final_accuracy"], n))
        lines.append(f"- Clarification loop: {q} question(s), {a} usable answer(s), {v} verified belief update(s), "
                     f"{f_ok}/{f_all} later model(s) following an answer.")
        lines.append("- Next: " + ("add tests the baseline cannot already pass" if insights and "ceiling" in " ".join(insights)
                                   else "run more runs for a reliable comparison" if n < 3 else "review per-round logs"))
    else:
        lines.append("- Not enough data yet: run both conditions.")
    lines += ["", "## Files", "", "- Per-run measurements: `<condition>/run<N>.json`; detailed logs: `logs/`; "
              "aggregate: `comparison.md`, `accuracy_by_round.csv`.", ""]
    path = exp_dir / "experiment_summary.md"
    write_atomic(path, "\n".join(lines))
    return path


# --------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=int, default=5, help="independent runs per condition (default 5)")
    p.add_argument("--rounds", type=int, default=10, help="rounds per run (default 10)")
    p.add_argument("--domain", default="blocksworld", help="source domain under Domains/ (read-only)")
    p.add_argument("--conditions", default="baseline,beliefdb", help="comma list of: baseline,beliefdb")
    p.add_argument("--experiment-id", default=None, help="reuse an id to resume; completed runs are skipped")
    p.add_argument("--description-file", default=None, help="initial description (default: source domain's description.txt)")
    p.add_argument("--feedback-file", default=str(EXPERIMENTS_DIR / "blocksworld_feedback.json"),
                   help="JSON with a 'feedback' list (or a plain list); feedback[i] is given after round i+1")
    p.add_argument("--answer-mode", choices=["oracle", "scripted", "skip"], default="oracle",
                   help="how the simulated human answers BeliefDB questions (BeliefDB condition only); "
                        "oracle = deterministic answers from the true PDDL, no LLM")
    p.add_argument("--answers-file", default=None, help="JSON list of answers for --answer-mode scripted")
    p.add_argument("--analyze-only", action="store_true", help="only rebuild the comparison from saved results")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    exp_id = args.experiment_id or time.strftime("exp%Y%m%d-%H%M%S")
    exp_dir = EXPERIMENTS_DIR / "results" / exp_id
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    unknown = [c for c in conditions if c not in CONDITIONS]
    if unknown:
        print(f"Unknown condition(s): {unknown}. Use baseline and/or beliefdb.")
        return 2

    if not args.analyze_only:
        from env_utils import load_dotenv
        load_dotenv(ROOT / ".env")
        import config

        source = config.ROOT / "Domains" / config.slugify_domain_name(args.domain)
        for needed in (source / "PDDL" / "True_model.domain.pddl", source / "Testcase"):
            if not needed.exists():
                print(f"Missing {needed}")
                return 2
        description = (Path(args.description_file).read_text(encoding="utf-8") if args.description_file
                       else (source / "description.txt").read_text(encoding="utf-8")).strip()
        raw = json.loads(Path(args.feedback_file).read_text(encoding="utf-8"))
        feedback = raw["feedback"] if isinstance(raw, dict) else raw
        scripted = json.loads(Path(args.answers_file).read_text(encoding="utf-8")) if args.answers_file else []

        if "beliefdb" in conditions:
            import requests
            try:
                requests.get(config.BELIEFDB_BASE_URL, timeout=5)
            except requests.RequestException as exc:
                print(f"BeliefDB is not reachable at {config.BELIEFDB_BASE_URL}: {exc}\n"
                      "Start it first, or run with --conditions baseline.")
                return 2

        true_model_text = (source / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
        install_wrappers(args, true_model_text, scripted)

        _write_json(exp_dir / "experiment_config.json", {
            "experiment_id": exp_id, "runs": args.runs, "rounds": args.rounds, "domain": args.domain,
            "conditions": conditions, "answer_mode": args.answer_mode, "model": config.MODEL_NAME,
            "description": description, "feedback": feedback,
        })

        for run_index in range(1, args.runs + 1):
            for condition in conditions:  # interleaved so API drift hits both conditions alike
                result_path = exp_dir / condition / f"run{run_index}.json"
                attempt = 1
                if result_path.exists():
                    previous = json.loads(result_path.read_text(encoding="utf-8"))
                    if previous.get("status") == "complete" and len(previous.get("rounds", [])) >= args.rounds:
                        say(f"Skipping {condition} run{run_index}: already complete.")
                        continue
                    attempt = int(previous.get("attempt", 1)) + 1
                say(f"{condition} | run {run_index}/{args.runs} | {args.rounds} rounds")
                run_one(exp_id=exp_id, condition=condition, run_index=run_index, attempt=attempt, args=args,
                        description=description, feedback=feedback, result_path=result_path)

    if not exp_dir.exists():
        print(f"No results at {exp_dir}")
        return 2
    summary = analyze(exp_dir, args.rounds)
    with quiet(exp_dir / "logs" / "reports.log"):
        write_reports(exp_dir, summary)
    path = write_summary(exp_dir, args)
    say(f"\nSummary: {path}")
    section = path.read_text(encoding="utf-8").split("## Final verdict")[1].split("\n## ")[0]
    for line in [l for l in section.splitlines() if l.strip()][:3]:
        say("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
