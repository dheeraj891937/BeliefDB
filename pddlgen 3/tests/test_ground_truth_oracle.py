from __future__ import annotations

from conftest import SAMPLE_DOMAIN

from clarification import build_conflict_question, build_question
from ground_truth_oracle import GroundTruthOracle

TRUE = """
(define (domain t) (:requirements :strips :negative-preconditions)
  (:predicates (clear ?b) (handempty ?c) (holding ?c ?b) (on ?a ?b) (ontable ?b ?t) (table-full ?t) (heavy ?b))
  (:action pickup-from-table :parameters (?c ?b ?t)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (ontable ?b ?t)) (not (table-full ?t))))
  (:action pickup-from-block :parameters (?c ?b ?u)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?u) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (on ?b ?u)) (clear ?u))))
"""


def divergence(subject, agent_rel, value, human_rel=None):
    return {"id": "d", "agentSubject": subject, "agentRelation": agent_rel, "agentValue": value,
            "humanRelation": human_rel, "humanValue": value if human_rel else None}


def act():
    return {"id": "a", "actType": "TELL", "utterance": ""}


def test_answers_from_ground_truth_without_any_llm():
    oracle = GroundTruthOracle(TRUE)
    # Name-matched: the true table pick-up frees table space ...
    q = build_question(act(), divergence("pickup-from-table", "does_not_delete", "table-full", "deletes"))
    assert oracle.answer(q) == "2"  # "the model is wrong: it makes table-full false"
    q = build_question(act(), divergence("pickup-from-table", "requires", "clear", "does_not_require"))
    assert oracle.answer(q) == "1"


def test_ambiguous_subject_is_answered_not_sure():
    # A generic "pick-up" covering table and block pick-up: only one frees table space.
    generic_model = """(define (domain g) (:predicates (holding ?c ?b) (handempty ?c) (clear ?b) (table-full ?t))
      (:action pick-up :parameters (?c ?b) :precondition (handempty ?c)
        :effect (and (holding ?c ?b) (not (handempty ?c)))))"""
    oracle = GroundTruthOracle(TRUE, lambda: (generic_model, {}))
    assert sorted(oracle.true_actions_for("pick-up")) == ["pickup-from-block", "pickup-from-table"]
    q = build_question(act(), divergence("pick-up", "does_not_delete", "table-full", "deletes"))
    assert oracle.answer(q) == "3"
    q = build_question(act(), divergence("pick-up", "does_not_require", "handempty", "requires"))
    assert oracle.answer(q) == "2"


def test_model_actions_are_matched_through_the_alignment():
    oracle = GroundTruthOracle(TRUE, lambda: (SAMPLE_DOMAIN, {"pick-up": "lift"}))
    assert "pickup-from-block" in oracle.true_actions_for("lift")


def test_conflict_question_picks_the_true_statement():
    oracle = GroundTruthOracle(TRUE)
    conflict = {
        "id": "c", "reason": "",
        "earlier": {"id": "b1", "subject": "pickup-from-table", "relation": "does_not_forbid", "value": "heavy",
                    "validFrom": "2026-10-09T00:00:00Z", "sourceStatement": "heavy is fine"},
        "later": {"id": "b2", "subject": "pickup-from-table", "relation": "forbids", "value": "heavy",
                  "validFrom": "2026-10-15T00:00:00Z", "sourceStatement": "no heavy"},
    }
    assert oracle.answer(build_conflict_question(conflict)) == "2"


def test_noisy_oracle_sometimes_gives_the_wrong_option_reproducibly():
    q = build_question(act(), divergence("pickup-from-table", "requires", "clear", "does_not_require"))
    answers = [GroundTruthOracle(TRUE, noise=0.5, seed=s).answer(q) for s in range(20)]
    assert set(answers) == {"1", "2"}
    assert answers == [GroundTruthOracle(TRUE, noise=0.5, seed=s).answer(q) for s in range(20)]
    assert GroundTruthOracle(TRUE, noise=0.0).answer(q) == "1"
