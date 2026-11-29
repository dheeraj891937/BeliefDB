from __future__ import annotations

from typing import Any

import pytest

from clarification import GroundingDialogue, build_question, match_correction
from interfaces import Claim, ClarificationQuestion


def divergence(div_id: str = "d1", **overrides: Any) -> dict[str, Any]:
    base = {
        "id": div_id,
        "relation": "does_not_require",
        "divergenceType": "CONTRADICTORY",
        "agentSubject": "pick-up",
        "agentRelation": "does_not_require",
        "agentValue": "clear",
        "humanRelation": "requires",
        "humanValue": "clear",
        "humanGroundedAt": None,
        "reason": "Agent believes ...",
    }
    base.update(overrides)
    return base


def act(act_id: str = "a1", div_id: str = "d1", act_type: str = "TELL", net: float = 0.1, status: str = "PLANNED"):
    return {"id": act_id, "divergenceId": div_id, "actType": act_type, "netUtility": net,
            "status": status, "utterance": "Note: based on my evidence ..."}


class ScriptedResponder:
    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.questions: list[ClarificationQuestion] = []

    def answer(self, question: ClarificationQuestion) -> str:
        self.questions.append(question)
        return self.answers.pop(0) if self.answers else ""


class FakeParser:
    def __init__(self, claims: list[Claim] | None = None) -> None:
        self.claims = claims or []
        self.texts: list[str] = []

    def parse(self, text, vocabulary=None):
        self.texts.append(text)
        return self.claims


def dialogue(responder, parser=None, max_questions=3, ingest=None):
    return GroundingDialogue(
        parser=parser or FakeParser(), vocabulary=None, responder=responder,
        max_questions=max_questions, ingest_human_claims=ingest,
    )


@pytest.mark.parametrize(
    "answer, outcome, relation, value",
    [
        ("1", "HUMAN_CONFIRMED", None, None),
        ("yes", "HUMAN_CONFIRMED", None, None),
        ("2", "HUMAN_CORRECTED", "requires", "clear"),
        ("No.", "HUMAN_CORRECTED", "requires", "clear"),
        ("3", "HUMAN_UNSURE", None, None),
    ],
)
def test_numbered_answers_map_to_structured_outcomes(fake_db, answer, outcome, relation, value):
    fake_db.acts = [act()]
    outcomes = dialogue(ScriptedResponder(answer)).generate("bw", [divergence()])
    assert [o.outcome for o in outcomes] == [outcome]
    recorded = fake_db.of("record_outcome")[0]
    assert recorded["outcome"] == outcome
    assert recorded["corrected_relation"] == relation
    assert recorded["corrected_value"] == value


def test_tell_and_confirm_acts_are_asked_not_only_ask(fake_db):
    fake_db.acts = [act("a1", "d1", "TELL"), act("a2", "d2", "CONFIRM"), act("a3", "d3", "ASK")]
    responder = ScriptedResponder("1", "1", "1")
    divergences = [divergence("d1"), divergence("d2"), divergence("d3")]
    outcomes = dialogue(responder).generate("bw", divergences)
    assert {q.act_type for q in responder.questions} == {"TELL", "CONFIRM", "ASK"}
    assert len(outcomes) == 3


def test_silent_closed_and_stale_acts_are_ignored(fake_db):
    fake_db.acts = [
        act("a1", "d1", "SILENT"),
        act("a2", "d1", "TELL", status="CLOSED"),
        act("a3", "gone", "TELL"),  # divergence no longer open
    ]
    responder = ScriptedResponder("1")
    assert dialogue(responder).generate("bw", [divergence("d1")]) == []
    assert responder.questions == []


def test_question_cap_and_skips_leave_acts_pending(fake_db):
    fake_db.acts = [act("a1", "d1", net=0.1), act("a2", "d2", net=0.3), act("a3", "d3", net=0.2)]
    responder = ScriptedResponder("", "1")
    divergences = [divergence("d1"), divergence("d2"), divergence("d3")]
    outcomes = dialogue(responder, max_questions=2).generate("bw", divergences)
    # Highest net utility first; blank answer = skipped (no outcome recorded); cap of 2.
    assert [q.act_id for q in responder.questions] == ["a2", "a3"]
    assert [o.act_id for o in outcomes] == ["a3"]
    assert [r["act_id"] for r in fake_db.of("record_outcome")] == ["a3"]


def test_previously_settled_divergence_is_reapplied_without_asking(fake_db):
    fake_db.acts = [act("a1", "d1")]
    responder = ScriptedResponder()
    settled = divergence("d1", humanGroundedAt="2026-10-18T10:00:00Z")
    outcomes = dialogue(responder, max_questions=0).generate("bw", [settled])
    assert responder.questions == []
    assert outcomes[0].auto_resolved
    recorded = fake_db.of("record_outcome")[0]
    assert (recorded["outcome"], recorded["corrected_relation"], recorded["corrected_value"]) == (
        "HUMAN_CORRECTED", "requires", "clear",
    )


def test_free_text_answer_is_parsed_into_a_structured_correction(fake_db):
    fake_db.acts = [act()]
    parser = FakeParser([Claim("pick-up", "requires", "clear", 0.9)])
    outcomes = dialogue(ScriptedResponder("You can only lift a block with nothing on it"), parser).generate(
        "bw", [divergence()]
    )
    assert outcomes[0].outcome == "HUMAN_CORRECTED"
    recorded = fake_db.of("record_outcome")[0]
    assert (recorded["corrected_relation"], recorded["corrected_value"]) == ("requires", "clear")
    assert recorded["statement"] == "You can only lift a block with nothing on it"


def test_unrelated_free_text_is_unsure_and_kept_as_human_facts(fake_db):
    fake_db.acts = [act()]
    kept = []
    parser = FakeParser([Claim("put-down", "adds", "handempty", 0.9)])
    outcomes = dialogue(
        ScriptedResponder("Putting down frees the hand"), parser, ingest=lambda c, t: kept.append((c, t))
    ).generate("bw", [divergence()])
    assert outcomes[0].outcome == "HUMAN_UNSURE"
    assert kept and kept[0][1] == "Putting down frees the hand"


def test_parser_failure_is_recorded_as_unsure(fake_db):
    class BrokenParser:
        def parse(self, text, vocabulary=None):
            raise RuntimeError("503")

    fake_db.acts = [act()]
    outcomes = dialogue(ScriptedResponder("some words"), BrokenParser()).generate("bw", [divergence()])
    assert outcomes[0].outcome == "HUMAN_UNSURE"


def test_match_correction_confirms_when_answer_restates_agent():
    claims = [Claim("pick-up", "does_not_require", "clear", 0.9)]
    assert match_correction(claims, divergence())[0] == "HUMAN_CONFIRMED"


def test_build_question_mentions_both_sides():
    question = build_question(act(), divergence())
    assert "pick-up" in question.question
    assert "does not require 'clear'" in question.question
    assert "requires 'clear' to be true beforehand" in question.question
    assert question.options[1].startswith("2) The model is wrong")


def test_ungrounded_divergence_without_human_side():
    question = build_question(act(), divergence(humanRelation=None, humanValue=None))
    assert question.question.endswith("Is that right?")


def test_unanswerable_question_is_closed_after_max_attempts(fake_db):
    """Two rounds of "(no answer)" then the question is closed and never re-asked."""
    attempts: dict[str, int] = {}
    fake_db.acts = [act("a1", "d1")]
    for _ in range(2):
        GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder(""),
                          max_questions=3, attempts=attempts).generate("bw", [divergence("d1")])
    assert fake_db.of("record_outcome")[-1]["outcome"] == "NO_RESPONSE"
    third = ScriptedResponder("1")
    GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=third,
                      max_questions=3, attempts=attempts).generate("bw", [divergence("d1")])
    assert third.questions == []


def test_repeated_not_sure_is_closed_too(fake_db):
    attempts: dict[str, int] = {}
    fake_db.acts = [act("a1", "d1")]
    for _ in range(3):
        GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("3"),
                          max_questions=3, attempts=attempts).generate("bw", [divergence("d1")])
    assert [r["outcome"] for r in fake_db.of("record_outcome")] == ["HUMAN_UNSURE", "HUMAN_UNSURE"]


def conflict():
    return {
        "id": "c1", "reason": "r",
        "earlier": {"id": "b-old", "subject": "stack", "relation": "forbids", "value": "sealed",
                    "validFrom": "2026-10-10T00:00:00Z", "sourceStatement": "Sealed blocks never go on others."},
        "later": {"id": "b-new", "subject": "stack", "relation": "does_not_forbid", "value": "sealed",
                  "validFrom": "2026-10-16T00:00:00Z", "sourceStatement": "Sealed blocks stack like any other."},
    }


def test_conflict_question_resolves_in_beliefdb(fake_db):
    responder = ScriptedResponder("1")
    dialog = dialogue(responder)
    outcomes = dialog.generate("bw", [], [conflict()])
    assert responder.questions[0].kind == "conflict"
    assert "2026-10-10" in responder.questions[0].question and "2026-10-16" in responder.questions[0].question
    assert fake_db.of("resolve_conflict") == [("c1", "b-old")]
    assert (outcomes[0].outcome, outcomes[0].corrected_relation) == ("CONFLICT_RESOLVED", "forbids")
    assert dialog.asked[0]["answer"] == "1"


def test_conflicts_are_asked_before_divergences_within_the_cap(fake_db):
    fake_db.acts = [act("a1", "d1")]
    responder = ScriptedResponder("2", "1")
    dialogue(responder, max_questions=1).generate("bw", [divergence("d1")], [conflict()])
    assert [q.kind for q in responder.questions] == ["conflict"]
    assert fake_db.of("resolve_conflict") == [("c1", "b-new")]
