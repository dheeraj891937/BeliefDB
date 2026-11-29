from __future__ import annotations

from pathlib import Path

import accuracy
from pddl_validation import check_action_keywords, check_required_types, extract_required_types_from_files

PROBLEM = "(define (problem p) (:domain d) (:objects c1 - crane a b - block t1 - table) (:init) (:goal (and)))"


def test_required_types_come_from_problem_objects():
    assert extract_required_types_from_files([PROBLEM]) == ["crane", "block", "table"]


def test_domain_missing_problem_types_is_rejected():
    untyped = "(define (domain d) (:types object) (:predicates (p)) (:action a :parameters () :effect (p)))"
    typed = "(define (domain d) (:types block table crane - object) (:predicates (p)) (:action a :effect (p)))"
    assert check_required_types(untyped, ["crane", "block", "table"])
    assert check_required_types(typed, ["crane", "block", "table"]) == []


def test_unknown_action_keyword_is_rejected():
    assert check_action_keywords("(define (domain d) (:action a :parameters () :preconditions (p) :effect (q)))")


def test_planner_results_are_cached_per_domain_and_problem(tmp_path, monkeypatch):
    calls = []

    def fake_raw(domain_file, problem_file, log_file, cwd=None):
        calls.append(cwd)
        assert cwd is not None and Path(cwd).exists()  # isolated working directory
        return "SOLVED", ["(a)"], "Solution found!"

    monkeypatch.setattr(accuracy, "_run_fast_downward_raw", fake_raw)
    monkeypatch.setattr(accuracy, "_RESULTS", {})
    domain, problem = tmp_path / "d.pddl", tmp_path / "p.pddl"
    domain.write_text("(define (domain d))")
    problem.write_text(PROBLEM)
    first = accuracy._run_fast_downward(domain, problem, tmp_path / "logs" / "1.log")
    second = accuracy._run_fast_downward(domain, problem, tmp_path / "logs" / "2.log")
    assert first[0] == second[0] == "SOLVED" and len(calls) == 1
    assert (tmp_path / "logs" / "2.log").read_text() == "Solution found!"  # cached result still logged
