"""Does structured persistent belief tracking (BeliefDB) help PDDLGen beyond ordinary
conversation history, and when?

Conditions (identical model, current query, generation budget, selection and held-out
problems; see experiments/memory_preregistration.md):
  baseline     current query only
  transcript   current query + raw text of every earlier-session statement (dated)
  beliefdb     current query + BeliefDB (structured beliefs, timestamps, correction-gated
               revision, open conflicts, relevance filter, clarification questions)
Ablations of beliefdb (run on spec["ablation_scenarios"]):
  beliefdb-no-clarify, beliefdb-no-correction, beliefdb-no-timestamps, beliefdb-structured-only

Scenarios: experiments/memory_scenarios.json (domain Domains/crane-memory). The generator
never sees the true model or the held-out problems; Fast Downward (evaluator) and the
simulated human (ground_truth_oracle, no LLM, optional noise) do.

Outputs in experiments/results/<id>/ (rewritten after every round, so partial results
survive interruptions):
  beliefdb_benefit_report.md   full report; experiment_summary.md  short version
  <scenario>/<condition>/run<N>.json (+ .audit.json for BeliefDB conditions)
  logs/                        full pipeline output per run

  python memory_experiment.py --verify-domain
  python memory_experiment.py --runs 1 --rounds 2                       # validation pilot
  python memory_experiment.py --runs 5 --rounds 3 --ablations --workers 6   # full evaluation
  python memory_experiment.py --experiment-id X --analyze-only
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import random
import re
import shutil
import statistics
import sys
import tempfile
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from experiment_report import fmt, mean, pct, quiet, say, table, write_atomic

ROOT = Path(__file__).resolve().parent
EXPERIMENTS_DIR = ROOT / "experiments"
SPEC_FILE = EXPERIMENTS_DIR / "memory_scenarios.json"
PREREG_FILE = EXPERIMENTS_DIR / "memory_preregistration.md"
MAIN_CONDITIONS = ["baseline", "transcript", "beliefdb"]
ABLATIONS = ["beliefdb-no-clarify", "beliefdb-no-correction", "beliefdb-no-timestamps", "beliefdb-structured-only"]
V2_ALL = ("HYBRID", "SCOPE", "VAGUE", "VERIFY", "REVISION", "CALIBRATE", "SELECT")
SETTINGS = {
    "baseline": {"beliefdb": False, "transcript": False},
    "transcript": {"beliefdb": False, "transcript": True},
    "beliefdb": {"beliefdb": True},
    "beliefdb-no-clarify": {"beliefdb": True, "max_questions": 0},
    "beliefdb-no-correction": {"beliefdb": True, "revision": "WEIGHTED"},
    "beliefdb-no-timestamps": {"beliefdb": True, "no_timestamps": True},
    "beliefdb-structured-only": {"beliefdb": True, "quotes": False},
    # BeliefDB v2 (flags documented in belief_v2.py). "beliefdb" above stays v1 = all v2 flags off.
    "beliefdb-v2": {"beliefdb": True, "v2": V2_ALL},
    **{f"beliefdb-v2-no-{flag.lower()}": {"beliefdb": True, "v2": tuple(x for x in V2_ALL if x != flag)}
       for flag in V2_ALL},
    **{f"beliefdb-v1-plus-{flag.lower()}": {"beliefdb": True, "v2": (flag,)} for flag in V2_ALL},
    # Exploratory mechanism controls: a belief-free "newest candidate wins" tie-break.
    "beliefdb-v2-newest-tiebreak": {"beliefdb": True, "v2": tuple(x for x in V2_ALL if x != "SELECT"), "tiebreak": "newest"},
    "transcript-newest-tiebreak": {"beliefdb": False, "transcript": True, "tiebreak": "newest"},
}
V2_CONDITIONS = [c for c in SETTINGS if "-v2" in c or "-v1-plus-" in c or c.endswith("-tiebreak")]
CURRENT_VALIDITY = {"current", "conflict-true"}
BENEFIT_MARGIN, BENEFIT_WINS, REGRESSION_MARGIN = 0.25, 4, 0.15


NETWORK_RETRIES, NETWORK_WAIT_S = 4, 45
_NETWORK_MARKERS = ("InfrastructureError", "TransportError", "ConnectionError", "NameResolution", "Max retries exceeded",
                    "Temporary failure in name resolution", "RemoteDisconnected", "ReadTimeout",
                    "Timeout", "timed out", "SSLError", "ConnectError")


def run_cell(job: tuple) -> str:
    """One scenario × condition × run cell, retried on network/infrastructure failures.
    Top-level so worker processes can run it; every attempt uses a fresh workspace and
    BeliefDB entity (run_one)."""
    exp_dir, scenario_id, condition, run_index, args, truth, true_text, spec_file = job
    spec = use_spec(spec_file)
    scenario = next(s for s in spec["scenarios"] if s["id"] == scenario_id)
    result: dict[str, Any] = {}
    for attempt in range(1, NETWORK_RETRIES + 1):
        result = run_one(exp_dir=exp_dir, spec=spec, scenario=scenario, condition=condition,
                         run_index=run_index, args=args, truth=truth, true_text=true_text)
        if result["status"] == "complete" or not is_network_failure(result):
            break
        if attempt < NETWORK_RETRIES:
            say(f"  network/auth failure; retrying {scenario_id} {condition} run{run_index} in "
                f"{NETWORK_WAIT_S}s (attempt {attempt + 1}/{NETWORK_RETRIES})")
            time.sleep(NETWORK_WAIT_S)
    return result.get("status", "failed")


class InfrastructureError(RuntimeError):
    """A tolerated failure (statement not stored, alignment failed) degraded this run."""


def check_infra(project: dict[str, Any]) -> None:
    errors = (project.get("beliefdb") or {}).get("infra_errors") or []
    if errors:
        raise InfrastructureError("run degraded by infrastructure failure: " + errors[0]["error"][:300])


def is_network_failure(result: dict[str, Any]) -> bool:
    """Infrastructure failure (no network, DNS, auth endpoint unreachable) rather than an
    experimental outcome: such a run is retried instead of being reported."""
    error = result.get("error") or ""
    return result.get("status") == "failed" and any(marker in error for marker in _NETWORK_MARKERS)


def _json(path: Path, data: Any) -> None:
    write_atomic(path, json.dumps(data, indent=2, ensure_ascii=False, default=str))


def build_query(spec: dict[str, Any], scenario: dict[str, Any]) -> str:
    parts = [spec["base_query"]] + [spec["rules"][rule] for rule in scenario["query_rules"]]
    if scenario.get("earlier_sessions_note"):
        parts.append(spec["earlier_sessions_note"])
    return " ".join(parts)


def history_items(scenario: dict[str, Any], now: datetime) -> list[dict[str, Any]]:
    """Every earlier-session statement with its time, oldest first."""
    items = []
    for session in scenario["history"]:
        for index, statement in enumerate(session["statements"]):
            at = now - timedelta(days=session["days_ago"]) + timedelta(minutes=index)
            items.append({**statement, "session": session["session"], "observed_at": at.isoformat()})
    return sorted(items, key=lambda item: item["observed_at"])


def build_transcript(items: list[dict[str, Any]]) -> str:
    return "\n".join(f"[{item['observed_at'][:10]}, session {item['session']}] {item['text']}" for item in items)


@contextlib.contextmanager
def condition_settings(condition: str):
    """Applies one condition's switches to the pipeline modules and restores them."""
    import config
    import main as pipeline
    import prompt

    settings = SETTINGS[condition]
    saved = (config.BELIEFDB_ENABLED, config.BELIEFDB_MAX_QUESTIONS_PER_ROUND, pipeline.HUMAN_REVISION_STRATEGY,
             prompt.SHOW_STATEMENT_QUOTES, prompt.SHOW_STATEMENT_DATES)
    saved_v2 = {f: getattr(config, f"BELIEFDB_V2_{f}") for f in config.BELIEFDB_V2_FLAGS}
    saved_tiebreak = config.SELECTION_TIEBREAK_MODE
    config.SELECTION_TIEBREAK_MODE = settings.get("tiebreak")
    for flag in config.BELIEFDB_V2_FLAGS:
        setattr(config, f"BELIEFDB_V2_{flag}", flag in settings.get("v2", ()))
    config.BELIEFDB_ENABLED = settings["beliefdb"]
    config.BELIEFDB_MAX_QUESTIONS_PER_ROUND = settings.get("max_questions", saved[1])
    pipeline.HUMAN_REVISION_STRATEGY = settings.get("revision", "CORRECTION_GATED")
    prompt.SHOW_STATEMENT_QUOTES = settings.get("quotes", True)
    prompt.SHOW_STATEMENT_DATES = not settings.get("no_timestamps", False)
    try:
        yield settings
    finally:
        (config.BELIEFDB_ENABLED, config.BELIEFDB_MAX_QUESTIONS_PER_ROUND, pipeline.HUMAN_REVISION_STRATEGY,
         prompt.SHOW_STATEMENT_QUOTES, prompt.SHOW_STATEMENT_DATES) = saved
        for flag, value in saved_v2.items():
            setattr(config, f"BELIEFDB_V2_{flag}", value)
        config.SELECTION_TIEBREAK_MODE = saved_tiebreak


# --------------------------------------------------------------------------
# Ground truth (evaluator only)
# --------------------------------------------------------------------------
HELDOUT_DIR = "Heldout"


def use_spec(spec_file: Path) -> dict[str, Any]:
    """Selects the scenario spec (and the held-out problem directory it names) for this process."""
    global SPEC_FILE, HELDOUT_DIR
    SPEC_FILE = Path(spec_file).resolve()
    spec = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    HELDOUT_DIR = spec.get("heldout_dir", "Heldout")
    return spec


def heldout_files(source: Path) -> list[Path]:
    return sorted((source / HELDOUT_DIR).glob("*.pddl"))


def heldout_truth(source: Path, log_dir: Path) -> dict[str, bool]:
    from accuracy import _run_fast_downward

    truth = {}
    for problem in heldout_files(source):
        status, _, _ = _run_fast_downward(source / "PDDL" / "True_model.domain.pddl", problem,
                                          log_dir / "truth" / f"{problem.stem}.log")
        if status not in ("SOLVED", "UNSOLVABLE"):
            raise RuntimeError(f"True model could not be evaluated on {problem.name}: {status}")
        truth[problem.stem] = status == "SOLVED"
    return truth


def evaluate_heldout(model_file: Path, source: Path, truth: dict[str, bool], log_dir: Path) -> dict[str, Any]:
    """Planner execution errors (ERROR/TIMEOUT: an invalid model) are kept apart from
    genuine planning disagreements (SOLVED vs UNSOLVABLE differing from the truth)."""
    from accuracy import _run_fast_downward, prefetch

    prefetch([(model_file, source / HELDOUT_DIR / f"{name}.pddl", log_dir / f"{name}.log") for name in truth])
    results = {}
    for name, expected in truth.items():
        status, _, _ = _run_fast_downward(model_file, source / HELDOUT_DIR / f"{name}.pddl", log_dir / f"{name}.log")
        valid = status in ("SOLVED", "UNSOLVABLE")
        results[name] = {"expected_solvable": expected, "status": status, "valid": valid,
                         "match": valid and (status == "SOLVED") == expected}
    return results


def subset_accuracy(heldout: dict[str, Any], names: list[str]) -> float | None:
    hits = [heldout[n]["match"] for n in names if n in heldout]
    return sum(hits) / len(hits) if hits else None


def verify_domain(spec: dict[str, Any]) -> int:
    """Held-out problems must separate each rule's wrong versions from the true model,
    and selection problems must not (else parent selection would teach the rule)."""
    from accuracy import _run_fast_downward

    source = ROOT / "Domains" / spec["domain"]
    true = (source / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
    variants = {
        "no-marked": true.replace("      (not (marked ?target))\n", ""),
        "marked-on-held": true.replace("(not (marked ?target))", "(not (marked ?b))"),
        "flagged-outdated": re.sub(r"\(ontable \?b \?t\)\n      \(not \(flagged \?t\)\)", "(ontable ?b ?t)", true),
        "no-flagged": true.replace("      (not (flagged ?t))\n", ""),
        "sealed-false-stmt": true.replace("      (not (sealed ?b))\n", ""),
        "sealed-on-target": true.replace("(not (sealed ?b))", "(not (sealed ?target))"),
        "no-heavy": true.replace("      (heavy-capable ?c)\n", ""),
    }
    tmp = Path(tempfile.mkdtemp())
    (tmp / "true.pddl").write_text(true, encoding="utf-8")
    leaks, separated = [], {name: [] for name in variants}
    for problem in heldout_files(source) + sorted((source / "Testcase").iterdir()):
        reference, _, _ = _run_fast_downward(tmp / "true.pddl", problem, tmp / "logs" / "true" / problem.stem)
        for name, text in variants.items():
            path = tmp / f"{name}.pddl"
            path.write_text(text, encoding="utf-8")
            status, _, _ = _run_fast_downward(path, problem, tmp / "logs" / name / problem.stem)
            if status != reference:
                (leaks if problem.parent.name == "Testcase" else separated[name]).append(f"{name}:{problem.stem}")
    for name, problems in separated.items():
        say(f"  {name:18} separated by held-out: {', '.join(p.split(':')[1] for p in problems) or 'NOTHING'}")
    say(f"  selection problems separating a variant (must be none): {leaks or 'none'}")
    return 0 if not leaks and all(separated.values()) else 1


# --------------------------------------------------------------------------
# One run
# --------------------------------------------------------------------------
def _events(paths) -> list[dict[str, Any]]:
    from json_utils import load_json

    data = load_json(paths.dialogue_file, [])
    return data if isinstance(data, list) else []


def _usage_delta(before: dict[str, dict[str, int]]) -> dict[str, Any]:
    from gemini_client import USAGE

    delta = {}
    for doing, now in USAGE.items():
        prev = before.get(doing, {})
        diff = {k: v - prev.get(k, 0) for k, v in now.items()}
        if diff["calls"]:
            delta[doing] = diff
    return {
        "calls": sum(d["calls"] for d in delta.values()),
        "prompt_tokens": sum(d["prompt_tokens"] for d in delta.values()),
        "output_tokens": sum(d["output_tokens"] + d["thinking_tokens"] for d in delta.values()),
        "by_purpose": delta,
    }


class OracleResponder:
    """Simulated human answering from the true PDDL (no LLM), optionally noisy."""

    def __init__(self, true_text: str, project_ref, noise: float, seed: int):
        from ground_truth_oracle import GroundTruthOracle

        def model_context():
            state = project_ref().get("beliefdb", {})
            path = state.get("selected_model_file")
            text = Path(path).read_text(encoding="utf-8") if path and Path(path).exists() else None
            return text, dict(state.get("alignment") or {})

        self.oracle = GroundTruthOracle(true_text, model_context, noise=noise, seed=seed)

    def answer(self, question):
        answer = self.oracle.answer(question)
        print(f"[BeliefDB {question.act_type}] {question.question}\n  options: {list(question.options)}\n"
              f"  [simulated human] {answer} (truthful: {self.oracle.log[-1]['truthful']})")
        return answer


def run_one(*, exp_dir: Path, spec: dict[str, Any], scenario: dict[str, Any], condition: str, run_index: int,
            args: argparse.Namespace, truth: dict[str, bool], true_text: str) -> dict[str, Any]:
    import config
    import main as pipeline
    from belief_parser import GeminiBeliefParser
    from gemini_client import USAGE, make_client
    from storage import initialize_project

    sid = scenario["id"]
    result_path = exp_dir / sid / condition / f"run{run_index}.json"
    log_file = exp_dir / "logs" / f"{sid}-{condition}-run{run_index}.log"
    config.DOMAINS_DIR = EXPERIMENTS_DIR / "workspaces" / exp_dir.name
    # A fresh BeliefDB entity per attempt: a retry must not inherit beliefs, resolved
    # conflicts or answers stored by the failed attempt it replaces.
    cell_prefix = f"{exp_dir.name}-{sid}-{condition}-run{run_index}".lower()
    for old in config.DOMAINS_DIR.glob(f"{cell_prefix}-a*") if config.DOMAINS_DIR.exists() else []:
        shutil.rmtree(old)  # only ever our own experiment workspaces
    paths = config.for_domain(f"{cell_prefix}-a{time.strftime('%m%d%H%M%S')}")
    source = ROOT / "Domains" / spec["domain"]
    query = build_query(spec, scenario)
    targets = [p for rule in scenario["target_rules"] for p in spec["heldout_targets"][rule]]
    controls = spec["heldout_targets"]["control"]
    grounding = [p for p in spec["object_grounding_problems"] if p in targets]
    seed = int(hashlib.sha256(f"{sid}|{run_index}".encode()).hexdigest()[:8], 16)
    now = datetime.now(timezone.utc)
    items = history_items(scenario, now)

    if paths.root.exists():
        shutil.rmtree(paths.root)  # only ever our own experiment workspace
    (paths.root / "PDDL").mkdir(parents=True)
    shutil.copy2(source / "PDDL" / "True_model.domain.pddl", paths.root / "PDDL" / "True_model.domain.pddl")
    shutil.copytree(source / "Testcase", paths.root / "Testcase")  # Heldout/ is NOT copied
    result: dict[str, Any] = {
        "scenario": sid, "condition": condition, "run": run_index, "status": "running", "entity_id": paths.name,
        "current_query": query, "target_problems": targets, "object_grounding_problems": grounding,
        "oracle_noise": scenario.get("oracle_noise", 0.0), "history": [], "rounds": [],
        "detail_log": str(log_file.relative_to(ROOT)),
    }
    _json(result_path, result)
    project: dict[str, Any] = {}
    responder = OracleResponder(true_text, lambda: project, scenario.get("oracle_noise", 0.0), seed)
    pipeline.CLARIFICATION_RESPONDER = responder
    pipeline.describe_accuracy = lambda accuracy: None

    try:
        with condition_settings(condition) as settings, quiet(log_file):
            transcript = build_transcript(items) if settings.get("transcript") else ""
            result["transcript"] = transcript
            project.update(initialize_project(paths, query))
            parser = GeminiBeliefParser(make_client())
            usage_before = copy.deepcopy(USAGE)
            seed_started = time.monotonic()
            if settings["beliefdb"]:
                order = list(items)
                if settings.get("no_timestamps"):
                    random.Random(seed).shuffle(order)
                for item in order:
                    claims = pipeline.record_human_statement(
                        paths, project, parser, item["text"], source_label=f"history:{item['session']}",
                        session_id=item["session"],
                        observed_at=None if settings.get("no_timestamps") else item["observed_at"],
                    )
                    analysis = (project.get("beliefdb", {}).get("statements") or [{}])[-1]
                    result["history"].append({**item, "claims": [[c.subject, c.relation, c.object, c.is_correction]
                                                                  for c in claims or []],
                                              "analysis": {k: analysis.get(k) for k in (
                                                  "scope", "domain_relevant", "status", "claims_extracted")}})
                pipeline.record_human_statement(paths, project, parser, query, source_label="current-query")
            result["seed"] = {"latency_s": round(time.monotonic() - seed_started, 2), **_usage_delta(usage_before)}
            check_infra(project)
            parents: list[tuple[str, str]] = []
            for round_number in range(1, args.rounds + 1):
                started, usage_before, asked_before = time.monotonic(), copy.deepcopy(USAGE), len(responder.oracle.log)
                updated, accuracy = pipeline.run_round(paths, project, query, parents, "", conversation_history=transcript)
                project.update(updated)
                if not accuracy:
                    raise RuntimeError(f"Round {round_number}: accuracy could not be computed.")
                check_infra(project)
                label = accuracy["selection"]["chosen"][0]
                model_file = pipeline.selected_model_path(paths, round_number, accuracy)
                heldout = evaluate_heldout(model_file, source, truth, paths.log_dir / f"Round{round_number}_heldout")
                record: dict[str, Any] = {
                    "round": round_number, "selected_model": label,
                    "selection_accuracy": accuracy["candidates"][label]["match_count"],
                    "selection_total": accuracy["candidates"][label]["total_testcases"],
                    "heldout": heldout,
                    "target_accuracy": subset_accuracy(heldout, targets),
                    "control_accuracy": subset_accuracy(heldout, controls),
                    "object_grounding_accuracy": subset_accuracy(heldout, grounding),
                    "invalid_model": any(not v["valid"] for v in heldout.values()),
                    "planner_errors": {k: v["status"] for k, v in heldout.items() if not v["valid"]},
                    "latency_s": round(time.monotonic() - started, 1),
                    "usage": _usage_delta(usage_before),
                }
                if settings["beliefdb"]:
                    record["beliefdb"] = beliefdb_round(paths, project, round_number, result["history"], model_file,
                                                        responder.oracle, responder.oracle.log[asked_before:])
                result["rounds"].append(record)
                _json(result_path, result)
                bdb = record.get("beliefdb") or {}
                say(f"  [{sid} | {condition} | run{run_index}] round {round_number}: target "
                    f"{pct(record['target_accuracy'])}, control {pct(record['control_accuracy'])}"
                    + (", INVALID MODEL" if record["invalid_model"] else "")
                    + (f", questions {len(bdb.get('questions', []))}" if settings["beliefdb"] else "")
                    + f", {record['usage']['calls']} Gemini calls, {record['latency_s']:.0f}s")
                parents = pipeline.next_round_parents(paths, round_number, accuracy)
                write_reports(exp_dir, spec, args)
        result["status"] = "complete"
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()
        say(f"  [{sid} | {condition} | run{run_index}] FAILED: {result['error']} (details: {log_file})")
    if SETTINGS[condition]["beliefdb"]:
        _json(result_path.with_suffix(".audit.json"), audit_chain(paths, result))
    _json(result_path, result)
    write_reports(exp_dir, spec, args)
    return result


def beliefdb_round(paths, project, round_number, history, model_file, oracle, oracle_log) -> dict[str, Any]:
    """BeliefDB's contribution this round, read from the pipeline's own logs and from
    the prompt input the generator actually received (round_input.json)."""
    from relation_registry import agent_world_claims

    events = [e for e in _events(paths) if e.get("round") == round_number]
    grounding = next((e for e in events if e.get("event") == "beliefdb_grounding"), {})
    clarifications = [e for e in events if e.get("event") == "beliefdb_clarification"]
    followups = [e for e in events if e.get("event") == "beliefdb_answer_followup"]
    round_input = json.loads((paths.pddl_dir / f"Round{round_number}" / "round_input.json").read_text("utf-8"))
    shown = round_input.get("grounded_context") or {}
    history_texts = {h["text"] for h in history}
    retrieved = [b for b in shown.get("humanModelBeliefs") or [] if b.get("sourceStatement") in history_texts]
    in_conflicts = {side.get("sourceStatement") for c in shown.get("openHumanConflicts") or []
                    for side in (c["earlier"], c["later"])}
    truth = [oracle.truth(b.get("subject"), b.get("relation"), b.get("value")) for b in retrieved]
    query_text = (round_input.get("user_feedback") or "") + " " + (round_input.get("domain_description") or "")
    presented = []
    for b in shown.get("humanModelBeliefs") or []:
        source = b.get("sourceStatement") or ""
        origin = ("history" if source in history_texts else "query" if source and source in query_text
                  else "dialogue" if b.get("conversationId") == "clarification" else "other")
        presented.append({"subject": b.get("subject"), "relation": b.get("relation"), "value": b.get("value"),
                          "confidence": b.get("confidence"), "grounded": bool(b.get("groundedAt")), "origin": origin,
                          "truth": oracle.truth(b.get("subject"), b.get("relation"), b.get("value"))})
    raw_shown = [u.get("text") for u in shown.get("unstructuredStatements") or []]
    answered = list(project.get("beliefdb", {}).get("answered", []))
    state = project.get("beliefdb", {})
    held = {(c.subject, c.relation, c.object) for c in agent_world_claims(
        model_file.read_text(encoding="utf-8"), confidence=0.9, alignment=state.get("alignment") or {})}
    facts = [{
        "text": h["text"], "session": h["session"], "validity": h["validity"], "relevant": h["relevant"],
        "rule": h.get("rule"),
        "retrieved_as_active": any(b.get("sourceStatement") == h["text"] for b in retrieved),
        "shown_raw": h["text"] in raw_shown,
        "shown_as_unresolved_conflict": h["text"] in in_conflicts,
        "claims_in_selected_model": sum(1 for c in h["claims"] if tuple(c[:3]) in held), "claims": len(h["claims"]),
    } for h in history]
    divergence_answers = [o for o in oracle_log if o["question_key"].startswith("divergence")]
    return {
        "questions": grounding.get("questions", []),
        "divergences_detected": grounding.get("divergences_detected", 0),
        "open_human_conflicts": grounding.get("open_human_conflicts", 0),
        "grounding_latency_s": grounding.get("latency_s"),
        "clarifications": [{k: e.get(k) for k in ("kind", "question", "answer", "outcome", "answer_claim",
                                                   "belief_update_verified", "auto_resolved")} for e in clarifications],
        "answer_followups": [{k: e.get(k) for k in ("question_key", "answer_claim", "model_follows_answer")}
                             for e in followups],
        "oracle": oracle_log,
        "questions_determinate": sum(1 for o in oracle_log if o["truthful"] != "3"),
        "questions_model_wrong": sum(1 for o in divergence_answers if o["truthful"] == "2")
                                 + sum(1 for o in oracle_log if o["question_key"].startswith("conflict")
                                       and o["truthful"] != "3"),
        "answers_wrong": sum(1 for o in oracle_log if o["truthful"] != "3" and o["given"] != o["truthful"]),
        "presented_beliefs": presented,
        "raw_statements_shown": raw_shown,
        "answered_claims": answered,
        "retrieved_claims": len(retrieved),
        "retrieved_claims_true": sum(1 for t in truth if t is True),
        "retrieved_claims_false": sum(1 for t in truth if t is False),
        "facts": facts,
    }


def audit_chain(paths, result: dict[str, Any]) -> dict[str, Any]:
    """historical statement -> BeliefDB records (status, revision, validity time) ->
    retrieval per round -> clarification -> selected model -> held-out targets."""
    import beliefdb_client

    try:
        stored = beliefdb_client._get(f"/api/v1/beliefs/entity/{paths.name}") or []
    except Exception as exc:  # audit is best-effort
        stored = [{"error": str(exc)}]
    ingests = [e for e in _events(paths) if e.get("event") == "beliefdb_ingest" and e.get("perspective") == "HUMAN_MODEL"]
    return {
        "entity_id": paths.name,
        "chain": [{
            "statement": h["text"], "session": h["session"], "observed_at": h["observed_at"],
            "label": {"relevant": h["relevant"], "validity": h["validity"], "rule": h["rule"]},
            "extracted_claims": next((e.get("claims") for e in ingests if e.get("statement") == h["text"]), None),
            "beliefdb_records": [
                {k: b.get(k) for k in ("id", "subject", "relation", "value", "status", "confidence", "validFrom",
                                       "validTo", "groundedAt", "parentBeliefId", "conversationId")}
                for b in stored if b.get("sourceStatement") == h["text"] and b.get("perspective") == "HUMAN_MODEL"
            ],
            "per_round": [{"round": r["round"], **next((f for f in (r.get("beliefdb") or {}).get("facts", [])
                                                        if f["text"] == h["text"]), {}),
                           "target_accuracy": r["target_accuracy"]} for r in result["rounds"]],
        } for h in result.get("history", [])],
        "clarifications_by_round": {r["round"]: (r.get("beliefdb") or {}).get("clarifications") for r in result["rounds"]},
        "answer_followups_by_round": {r["round"]: (r.get("beliefdb") or {}).get("answer_followups")
                                      for r in result["rounds"]},
    }


# --------------------------------------------------------------------------
# Aggregation and reports
# --------------------------------------------------------------------------
def load_runs(exp_dir: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(exp_dir.glob("*/*/run*.json"))
            if not p.name.endswith(".audit.json")]


def sd(values: list[float]) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.stdev(values), 3) if len(values) > 1 else (0.0 if values else None)


def final_target(run: dict[str, Any]) -> float | None:
    """Primary outcome of one run. A completed run scores its final round. A run that
    failed for a non-infrastructure reason (e.g. no valid candidate batch after all
    generation attempts) produced no usable model, so -- like an invalid model -- it
    counts as a failure (0). Runs lost to network/infrastructure failures say nothing
    about the condition and are excluded (None)."""
    if run["status"] == "complete" and run["rounds"]:
        return run["rounds"][-1]["target_accuracy"]
    if run["status"] == "failed" and not is_network_failure(run):
        return 0.0
    return None


def cell(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregates of one scenario × condition."""
    scored = [r for r in runs if final_target(r) is not None]
    done = [r for r in scored if r["rounds"]]
    final = [r["rounds"][-1] for r in done if r["status"] == "complete"]
    rounds = [x for r in done for x in r["rounds"]]
    targets = [final_target(r) for r in scored]
    out = {
        "n": len(scored), "n_complete": sum(1 for r in scored if r["status"] == "complete"),
        "generation_failures": sum(1 for r in scored if r["status"] == "failed"),
        "excluded_infrastructure": sum(1 for r in runs if final_target(r) is None and r["status"] != "running"),
        "by_run": {r["run"]: final_target(r) for r in scored},
        "target": mean(targets), "target_sd": sd(targets),
        "control": mean([x["control_accuracy"] for x in final]),
        "grounding": mean([x["object_grounding_accuracy"] for x in final]),
        "invalid_rate": mean([1.0 if x["invalid_model"] else 0.0 for x in rounds]),
        "latency": mean([x["latency_s"] for x in rounds]),
        "calls": mean([x["usage"]["calls"] for x in rounds]),
        "tokens": mean([x["usage"]["prompt_tokens"] + x["usage"]["output_tokens"] for x in rounds]),
        "seed_calls": mean([r.get("seed", {}).get("calls") for r in done]),
    }
    bdb = [x["beliefdb"] for x in rounds if "beliefdb" in x]
    if bdb:
        first = [r["rounds"][0]["beliefdb"] for r in done if "beliefdb" in r["rounds"][0]]
        current = [f for b in first for f in b["facts"] if f["relevant"] and f["validity"] in CURRENT_VALIDITY]
        true_c = sum(b["retrieved_claims_true"] for b in first)
        false_c = sum(b["retrieved_claims_false"] for b in first)
        asked = sum(len(b["oracle"]) for b in bdb)
        follow = [f for b in bdb for f in b["answer_followups"]]
        out.update({
            "retrieval_precision": true_c / (true_c + false_c) if true_c + false_c else None,
            "retrieval_recall": (sum(1 for f in current if f["retrieved_as_active"]) / len(current)) if current else None,
            "stale_claims": false_c,
            "irrelevant_retrieved": sum(1 for b in first for f in b["facts"]
                                        if not f["relevant"] and f["retrieved_as_active"]),
            "questions": asked,
            "clar_precision": sum(b["questions_determinate"] for b in bdb) / asked if asked else None,
            "clar_usefulness": sum(b["questions_model_wrong"] for b in bdb) / asked if asked else None,
            "answers_wrong": sum(b["answers_wrong"] for b in bdb),
            "utilization": sum(1 for f in follow if f["model_follows_answer"]) / len(follow) if follow else None,
            "verified_updates": sum(1 for b in bdb for c in b["clarifications"] if c.get("belief_update_verified")),
        })
    return out


def paired(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """BeliefDB-style condition a vs comparison b, paired by run index."""
    runs = sorted(set(a["by_run"]) & set(b["by_run"]))
    diffs = [a["by_run"][r] - b["by_run"][r] for r in runs if a["by_run"][r] is not None and b["by_run"][r] is not None]
    return {"n": len(diffs), "mean_diff": mean(diffs), "sd_diff": sd(diffs), "p": permutation_p(diffs),
            "a_ge_b": sum(1 for d in diffs if d >= -1e-9), "wins": sum(1 for d in diffs if d > 1e-9),
            "losses": sum(1 for d in diffs if d < -1e-9)}


def permutation_p(diffs: list[float], samples: int = 20000) -> float | None:
    """Two-sided paired sign-flip permutation test on the mean difference (exact up to
    12 pairs, Monte Carlo above). Post-hoc: the pre-registration defined no test."""
    import itertools

    if not diffs:
        return None
    observed = abs(sum(diffs)) - 1e-12
    if len(diffs) <= 12:
        flips = list(itertools.product((1, -1), repeat=len(diffs)))
        return sum(abs(sum(s * d for s, d in zip(signs, diffs))) >= observed for signs in flips) / len(flips)
    rng = random.Random(0)
    return sum(abs(sum(d * rng.choice((1, -1)) for d in diffs)) >= observed for _ in range(samples)) / samples


def paired_diffs(a: dict[str, Any], b: dict[str, Any]) -> list[float]:
    runs = sorted(set(a["by_run"]) & set(b["by_run"]))
    return [a["by_run"][r] - b["by_run"][r] for r in runs if a["by_run"][r] is not None and b["by_run"][r] is not None]


def benefit(p: dict[str, Any], runs_required: int) -> str:
    if p["n"] < runs_required:
        return f"insufficient runs ({p['n']}/{runs_required})"
    ok = (p["mean_diff"] or 0) >= BENEFIT_MARGIN and p["a_ge_b"] >= BENEFIT_WINS
    return "BENEFIT" if ok else "no benefit"


def write_reports(exp_dir: Path, spec: dict[str, Any], args: argparse.Namespace) -> Path:
    runs = load_runs(exp_dir)
    ids = [s["id"] for s in spec["scenarios"]]
    conditions = [c for c in MAIN_CONDITIONS + ABLATIONS + V2_CONDITIONS if any(r["condition"] == c for r in runs)]
    cells = {(s, c): cell([r for r in runs if r["scenario"] == s and r["condition"] == c])
             for s in ids for c in conditions}
    present = [s for s in ids if any(cells[(s, c)]["n"] for c in conditions)]
    runs_required = 5
    hdr = (f"_Updated {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · experiment `{exp_dir.name}` · "
           f"{args.runs} run(s) × {args.rounds} round(s) requested · spec sha256 "
           f"`{hashlib.sha256(SPEC_FILE.read_bytes()).hexdigest()[:16]}`. Measured values only; "
           "*Interpretation* lines are labelled. A pilot (< 5 runs) cannot satisfy the pre-registered criteria._")

    L = ["# BeliefDB benefit report", "", hdr, ""]
    L += ["## 1. Design", "",
          "Question: does structured persistent belief tracking help PDDL domain generation beyond ordinary "
          "conversation history, and when? Pre-registered predictions and criteria: "
          "`experiments/memory_preregistration.md`.", "",
          "| condition | information given to the generator |", "|---|---|",
          "| baseline | current query only |",
          "| transcript | current query + raw text of all earlier-session statements (dated) |",
          "| beliefdb | current query + BeliefDB-retrieved beliefs (relevance-filtered, dated, corrections applied, "
          "open conflicts shown) + up to 3 clarification answers/round from a simulated user |", "",
          "Identical across conditions: Gemini model, current query, 6 candidates/round, parent selection, 16 "
          "selection problems, 13 held-out problems (never shown to the generator). Primary outcome: held-out "
          "**target** accuracy of the selected model in the final round. Simulated user: answers from the true "
          "PDDL without an LLM (S10: 30% wrong answers).", ""]

    L += ["## 2. Results per scenario (final round, mean ± sd over runs)", ""]
    rows = []
    for s in present:
        for c in MAIN_CONDITIONS:
            if c not in conditions or not cells[(s, c)]["n"]:
                continue
            x = cells[(s, c)]
            rows.append([s, c, f"{x['n_complete']}/{x['n']}" + (f" ({x['generation_failures']} gen. fail)"
                                                                 if x["generation_failures"] else ""),
                         f"{pct(x['target'])} ± {pct(x['target_sd'])}",
                         pct(x["control"]), pct(x["grounding"]), pct(x["invalid_rate"]), fmt(x["latency"], 0),
                         fmt(x["calls"], 1), fmt(x["tokens"], 0)])
    L += table(["scenario", "condition", "runs done", "target acc", "control acc", "object grounding",
                "invalid-model rate", "s/round", "Gemini calls/round", "tokens/round"], rows) + [""]

    L += ["## 3. Improvement and pre-registered criteria", "",
          f"Benefit = mean paired difference ≥ {BENEFIT_MARGIN} **and** BeliefDB ≥ comparison in ≥ "
          f"{BENEFIT_WINS}/5 runs. Regression (controls S1, S5, S7) = BeliefDB > {REGRESSION_MARGIN} below baseline.", ""]
    rows, verdict_rows = [], {}
    for s in present:
        if not all(c in conditions and cells[(s, c)]["n"] for c in MAIN_CONDITIONS):
            continue
        vb, vt = paired(cells[(s, "beliefdb")], cells[(s, "baseline")]), paired(cells[(s, "beliefdb")], cells[(s, "transcript")])
        tb = paired(cells[(s, "transcript")], cells[(s, "baseline")])
        verdict_rows[s] = (vb, vt, tb)
        rows.append([s, f"{fmt(vb['mean_diff'])} (W{vb['wins']}/L{vb['losses']}, p={fmt(vb['p'], 3)})",
                     benefit(vb, runs_required),
                     f"{fmt(vt['mean_diff'])} (W{vt['wins']}/L{vt['losses']}, p={fmt(vt['p'], 3)})",
                     benefit(vt, runs_required),
                     f"{fmt(tb['mean_diff'])} (W{tb['wins']}/L{tb['losses']}, p={fmt(tb['p'], 3)})"])
    L += table(["scenario", "BeliefDB − baseline", "vs baseline", "BeliefDB − transcript", "vs transcript",
                "transcript − baseline"], rows) + [""]
    history = [s for s in verdict_rows if s.split("-")[0] not in ("S1", "S5", "S7")]
    if history:
        pooled = {
            "BeliefDB − transcript": [d for s in history for d in paired_diffs(cells[(s, "beliefdb")], cells[(s, "transcript")])],
            "BeliefDB − baseline": [d for s in history for d in paired_diffs(cells[(s, "beliefdb")], cells[(s, "baseline")])],
            "transcript − baseline": [d for s in history for d in paired_diffs(cells[(s, "transcript")], cells[(s, "baseline")])],
        }
        L += ["*Post-hoc statistics (not pre-registered):* p = two-sided paired sign-flip permutation test on the "
              "mean difference. With 5 paired runs the smallest attainable p is 0.0625 (all 5 runs in one direction), "
              "so no single scenario can reach p < 0.05; pooled over the history scenarios "
              f"({', '.join(s.split('-')[0] for s in history)}):", ""]
        def p_text(value: float | None) -> str:
            return "p < 0.0001" if value is not None and value < 1e-4 else f"p = {fmt(value, 4)}"

        L += [f"- {name}: mean {fmt(mean(d), 3)} over {len(d)} paired runs, {p_text(permutation_p(d))}"
              for name, d in pooled.items()] + [""]
    overall = {c: mean([cells[(s, c)]["target"] for s in present if c in conditions and cells[(s, c)]["n"]])
               for c in MAIN_CONDITIONS if c in conditions}
    L += ["Overall (mean of scenario means, target accuracy): "
          + ", ".join(f"{c} {pct(v)}" for c, v in overall.items()), ""]

    L += ["## 4. BeliefDB mechanics", ""]
    rows = []
    for s in present:
        x = cells.get((s, "beliefdb"))
        if x and x["n"] and "questions" in x:
            rows.append([s, pct(x["retrieval_precision"]), pct(x["retrieval_recall"]), x["stale_claims"],
                         x["irrelevant_retrieved"], x["questions"], pct(x["clar_precision"]), pct(x["clar_usefulness"]),
                         x["answers_wrong"], pct(x["utilization"]), x["verified_updates"], fmt(x["seed_calls"], 1)])
    L += table(["scenario", "retrieval precision", "recall", "false claims retrieved", "irrelevant retrieved",
                "questions", "clar. precision", "clar. usefulness", "wrong answers", "answer utilization",
                "verified updates", "history-ingest calls"], rows)
    L += ["", "Retrieval is measured on the round-1 prompt; claim truth is judged against the true model by the "
          "oracle. Clarification precision = questions with a determinate true answer; usefulness = questions "
          "where the model (or one side of a conflict) was wrong; utilization = later selected models that "
          "follow a recorded answer.", ""]

    L += ["## 5. Ablations (target accuracy, final round)", ""]
    abl = [c for c in ABLATIONS if c in conditions]
    if abl:
        rows = []
        for s in spec.get("ablation_scenarios", []):
            if (s, "beliefdb") in cells and cells[(s, "beliefdb")]["n"]:
                rows.append([s, pct(cells[(s, "beliefdb")]["target"])]
                            + [pct(cells[(s, c)]["target"]) if cells[(s, c)]["n"] else "—" for c in abl])
        L += table(["scenario", "beliefdb (full)"] + abl, rows) + [""]
    else:
        L += ["Not run yet (`--ablations`).", ""]

    L += ["## 6. Representative traces", ""] + traces(runs) + [""]
    L += ["## 7. Limitations and confounds", "",
          "- The domain, rules and scenarios were written by the experimenters; scenarios were frozen "
          "(pre-registered) before results, but are not independent.",
          "- Beliefs are predicate-level (activity, relation, predicate): which object a rule applies to is carried "
          "only by the quoted user wording, and conditional rules are expressed as a restriction on the activity.",
          "- The simulated user is a deterministic oracle (noisy only in S10); real users are less consistent.",
          "- Belief extraction, correction detection and action alignment use Gemini and are themselves "
          "stochastic; their outputs are logged per run.",
          "- Generation runs at temperature 1.0: run-to-run variance is large relative to 2–3 target problems "
          "per rule.",
          "- The BeliefDB condition makes extra Gemini calls (extraction, alignment), reported as cost.",
          "- One round (S3, beliefdb-no-correction, run 1, round 3) was generated without BeliefDB context after an "
          "unexplained HTTP 500 from BeliefDB; that run still scored 100%, like the rest of its cell, so it cannot "
          "have inflated the result. Such rounds are not yet caught by the infrastructure check.", ""]
    L += ["## 8. Verdict", ""] + verdict(verdict_rows, cells, conditions, runs_required) + [""]
    L += ["## 9. Deviations from the pre-registration", "",
          "- None to the scenarios, held-out problems, conditions, metrics or criteria.",
          "- Infrastructure fix after the validation pilot (applies to every condition): local PDDL validation now "
          "rejects unknown action keywords (the pilot's S2 baseline run produced six candidates using "
          "`:preconditions`, which Fast Downward cannot parse; they had passed the old checks). Such batches are "
          "now regenerated like any other invalid batch.",
          "- Infrastructure robustness (after the pilot hit network outages): runs that fail on network/auth errors, "
          "or in which a tolerated failure silently weakened the BeliefDB condition (a history statement not stored, "
          "action alignment failed), are invalidated and rerun instead of reported; Gemini requests time out after "
          "5 minutes instead of hanging, and all Gemini clients share one set of credentials (one token fetch "
          "per hour instead of per call, which removes most DNS-dependent auth lookups).",
          "- Pilot found that a retried run reused the failed attempt's BeliefDB entity (its beliefs and resolved "
          "conflicts leaked into the retry); every attempt now gets a fresh entity, and the affected pilot cells "
          "were invalidated and rerun.",
          "- Pilot found that a belief confirmed through a clarification question carried the question text instead "
          "of the user's wording, losing which object the rule applies to (S6). The prompt now quotes the user's own "
          "statement for such beliefs.",
          "- Evaluator bug (pre-existing, all conditions): a planner timeout crashed the whole round's scoring "
          "(TimeoutExpired output is bytes); it is now scored as a TIMEOUT for that test case.",
          "- Validation also rejects candidates that do not declare the object types the test problems use "
          "(e.g. `(:types object)` only), which Fast Downward cannot load; such batches are regenerated.",
          "- Analysis: a run that ended because no valid candidate batch was produced after all generation "
          "attempts counts as a failure (target 0), like an invalid model; runs lost to network/infrastructure "
          "failures are excluded and counted separately. The held-out set has 13 problems (the pre-registration "
          "text said 15 by mistake; the set itself was fixed before the pilot).",
          "- Speed (no effect on results): Fast Downward runs execute in parallel in isolated directories with "
          "a per-process result cache (verified identical to sequential evaluation), and experiment cells run "
          "in parallel worker processes (`--workers`).", ""]
    path = exp_dir / "beliefdb_benefit_report.md"
    write_atomic(path, "\n".join(L))

    short = ["# Experiment summary — " + exp_dir.name, "", hdr, "", "## Target accuracy (final round)", ""]
    rows = [[s] + [pct(cells[(s, c)]["target"]) if c in conditions and cells[(s, c)]["n"] else "—"
                   for c in MAIN_CONDITIONS] for s in present]
    short += table(["scenario"] + MAIN_CONDITIONS, rows) + ["", "## Verdict", ""]
    short += verdict(verdict_rows, cells, conditions, runs_required)
    short += ["", f"Full report: `{path.name}`; per-run files `<scenario>/<condition>/run<N>.json`; logs `logs/`.", ""]
    write_atomic(exp_dir / "experiment_summary.md", "\n".join(short))
    return path


def traces(runs: list[dict[str, Any]]) -> list[str]:
    out = []
    bdb = [r for r in runs if r["condition"] == "beliefdb" and r["rounds"]]
    success = next((r for r in bdb if r["rounds"][-1]["target_accuracy"] == 1.0 and r["history"]), None)
    failure = next((r for r in bdb if (r["rounds"][-1]["target_accuracy"] or 0) < 1.0 and r["history"]), None)
    for title, run in (("Success", success), ("Failure", failure)):
        if not run:
            continue
        out.append(f"**{title}: {run['scenario']} run{run['run']}** (final target {pct(run['rounds'][-1]['target_accuracy'])})")
        for h in run["history"]:
            if h["relevant"]:
                out.append(f"- {h['observed_at'][:10]} {h['session']} ({h['validity']}): “{h['text'][:110]}” → claims "
                           f"{[tuple(c[:3]) for c in h['claims']]}")
        for x in run["rounds"]:
            b = x["beliefdb"]
            facts = ", ".join(f"{f['validity']}: {'in prompt' if f['retrieved_as_active'] else 'conflict' if f['shown_as_unresolved_conflict'] else 'not in prompt'}"
                              f" / model {f['claims_in_selected_model']}/{f['claims']}" for f in b["facts"] if f["relevant"])
            qa = "; ".join(f"{o['question_key']} → {o['given']} (truth {o['truthful']})" for o in b["oracle"]) or "no questions"
            failed = [k for k, v in x["heldout"].items() if not v["match"]]
            out.append(f"- round {x['round']}: {facts}. Questions: {qa}. Held-out failures: {failed or 'none'}")
        out.append("")
    return out or ["(no BeliefDB runs with history yet)"]


def verdict(rows, cells, conditions, runs_required) -> list[str]:
    if not rows:
        return ["- Not enough data: each scenario needs all three main conditions."]
    n_min = min(min(vb["n"], vt["n"]) for vb, vt, _ in rows.values())
    lines = []
    over_t = [s for s, (vb, vt, tb) in rows.items() if (vt["mean_diff"] or 0) > 1e-9]
    under_t = [s for s, (vb, vt, tb) in rows.items() if (vt["mean_diff"] or 0) < -1e-9]
    over_b = [s for s, (vb, vt, tb) in rows.items() if (vb["mean_diff"] or 0) > 1e-9]
    t_over_b = [s for s, (vb, vt, tb) in rows.items() if (tb["mean_diff"] or 0) > 1e-9]
    lines.append(f"- Measured (target accuracy, final round, {n_min} paired run(s) minimum): BeliefDB above baseline "
                 f"in {over_b or 'none'}; transcript above baseline in {t_over_b or 'none'}; BeliefDB above "
                 f"transcript in {over_t or 'none'}; below transcript in {under_t or 'none'}.")
    regress = []
    for s in ("S1-current-context", "S5-irrelevant-history", "S7-similar-predicate-distractors"):
        if s in rows and cells[(s, "baseline")]["target"] is not None:
            b, m = cells[(s, "baseline")], cells[(s, "beliefdb")]
            if (b["target"] - m["target"]) > REGRESSION_MARGIN or ((b["control"] or 0) - (m["control"] or 0)) > REGRESSION_MARGIN:
                regress.append(s)
    lines.append(f"- Control regressions (> {REGRESSION_MARGIN}): {regress or 'none measured'}.")
    if n_min < runs_required:
        lines.append(f"- **No pre-registered verdict yet**: {n_min} run(s) < {runs_required}. Treat the numbers above "
                     "as a validation pilot only.")
        return lines
    beyond = [s for s in ("S3-historical-correction", "S6-conflicting-timestamps", "S10-noisy-user", "S11-multi-fact",
                          "S12-long-history") if s in rows and benefit(rows[s][1], runs_required) == "BENEFIT"]
    memory = [s for s, (vb, vt, tb) in rows.items()
              if benefit(vb, runs_required) == "BENEFIT" and benefit(tb, runs_required) == "BENEFIT"]
    if len(beyond) >= 2 and not regress:
        lines.append(f"- **Verdict:** structured memory adds measurable value beyond conversation history "
                     f"(benefit over transcript in {beyond}).")
    elif memory:
        lines.append(f"- **Verdict:** persistent memory helps (both history conditions beat baseline in {memory}), "
                     "but the evidence does not show that structure adds value beyond the raw transcript"
                     + (f" (benefit over transcript only in {beyond})." if beyond else "."))
    else:
        lines.append("- **Verdict:** no pre-registered evidence of benefit.")
    return lines


# --------------------------------------------------------------------------
def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--rounds", type=int, default=2)
    p.add_argument("--scenarios", default="all", help="comma list of scenario ids, or 'all'")
    p.add_argument("--conditions", default=",".join(MAIN_CONDITIONS))
    p.add_argument("--ablations", action="store_true", help="also run the ablations on spec['ablation_scenarios']")
    p.add_argument("--experiment-id", default=None)
    p.add_argument("--analyze-only", action="store_true")
    p.add_argument("--verify-domain", action="store_true")
    p.add_argument("--runs-override", default="",
                   help="per-scenario or per-cell run counts, e.g. 'S9-ambiguous-history=15' or "
                        "'C1-vague-marked@beliefdb=12' (comma-separated; a cell entry wins over a scenario entry)")
    p.add_argument("--spec", default=None, help="scenario spec JSON (default: the original memory_scenarios.json)")
    p.add_argument("--workers", type=int, default=1,
                   help="experiment cells run in parallel worker processes (independent workspaces and "
                        "BeliefDB entities); planner threads are shared out between them")
    args = p.parse_args()

    spec = use_spec(args.spec or SPEC_FILE)
    from env_utils import load_dotenv
    load_dotenv(ROOT / ".env")
    if args.verify_domain:
        say("Verifying held-out design for Domains/" + spec["domain"])
        return verify_domain(spec)
    exp_id = args.experiment_id or time.strftime("benefit%Y%m%d-%H%M%S")
    exp_dir = EXPERIMENTS_DIR / "results" / exp_id
    if args.analyze_only:
        say(f"Report: {write_reports(exp_dir, spec, args)}")
        return 0

    import config
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    unknown = [c for c in conditions if c not in SETTINGS]
    if unknown:
        say(f"Unknown condition(s): {unknown}")
        return 2
    scenarios = [s for s in spec["scenarios"] if args.scenarios == "all" or s["id"] in args.scenarios.split(",")]
    plan = [(s, c) for s in scenarios for c in conditions]
    if args.ablations:
        plan += [(s, c) for s in scenarios if s["id"] in spec.get("ablation_scenarios", []) for c in ABLATIONS]
    if any(SETTINGS[c]["beliefdb"] for _, c in plan):
        import requests
        try:
            requests.get(config.BELIEFDB_BASE_URL, timeout=5)
        except requests.RequestException as exc:
            say(f"BeliefDB is not reachable at {config.BELIEFDB_BASE_URL}: {exc}")
            return 2
    source = ROOT / "Domains" / spec["domain"]
    truth = heldout_truth(source, exp_dir / "logs")
    true_text = (source / "PDDL" / "True_model.domain.pddl").read_text(encoding="utf-8")
    _json(exp_dir / "experiment_config.json", {
        "experiment_id": exp_id, "runs": args.runs, "rounds": args.rounds, "plan": [[s["id"], c] for s, c in plan],
        "model": config.MODEL_NAME, "beliefdb_url": config.BELIEFDB_BASE_URL, "heldout_truth": truth,
        "spec_sha256": hashlib.sha256(SPEC_FILE.read_bytes()).hexdigest(),
        "prereg_sha256": hashlib.sha256(PREREG_FILE.read_bytes()).hexdigest() if PREREG_FILE.exists() else None,
    })
    say(f"Experiment {exp_id}: {len(plan)} scenario×condition cells × {args.runs} run(s) × {args.rounds} round(s). "
        f"Report: {exp_dir / 'beliefdb_benefit_report.md'}")
    overrides = dict(item.split("=") for item in args.runs_override.split(",") if item.strip())
    max_runs = max([args.runs] + [int(v) for v in overrides.values()])
    jobs = []
    for run_index in range(1, max_runs + 1):
        for scenario, condition in plan:  # interleaved so API drift hits all conditions alike
            wanted = overrides.get(f"{scenario['id']}@{condition}", overrides.get(scenario["id"], args.runs))
            if run_index > int(wanted):
                continue
            done = exp_dir / scenario["id"] / condition / f"run{run_index}.json"
            if done.exists() and json.loads(done.read_text("utf-8")).get("status") == "complete":
                continue
            jobs.append((exp_dir, scenario["id"], condition, run_index, args, truth, true_text, SPEC_FILE))
    if args.workers > 1 and len(jobs) > 1:
        import multiprocessing
        import os
        from concurrent.futures import ProcessPoolExecutor

        workers = min(args.workers, len(jobs))
        os.environ["PLANNER_WORKERS"] = str(max(2, (os.cpu_count() or 4) // workers))
        say(f"Running {len(jobs)} cell(s) on {workers} worker processes.")
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            list(pool.map(run_cell, jobs))
    else:
        for job in jobs:
            run_cell(job)
    path = write_reports(exp_dir, spec, args)
    say(f"\nDone. Report: {path}")
    section = path.read_text("utf-8").split("## 8. Verdict")[1].split("\n## ")[0]
    for line in [l for l in section.splitlines() if l.strip()]:
        say("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
