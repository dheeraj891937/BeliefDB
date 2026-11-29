from __future__ import annotations

from typing import Any

import pytest

import belief_v2
import config
from clarification import GroundingDialogue
from interfaces import Claim
from tests.test_clarification import FakeParser, ScriptedResponder


class Paths:
    name = "dom"


def make_state() -> dict[str, Any]:
    return {}


def add(state, text="Be careful with flagged things.", predicates=("flagged",), hint="forbids", at="2026-01-01T00:00:00Z"):
    belief_v2.add_unstructured(state, text=text, observed_at=at, session="s1", predicates=tuple(predicates), hint=hint)


@pytest.fixture(autouse=True)
def reset_flags(monkeypatch):
    for f in config.BELIEFDB_V2_FLAGS:
        monkeypatch.setattr(config, f"BELIEFDB_V2_{f}", False)


def test_flags_off_reproduces_v1_behaviour():
    assert not belief_v2.parses_scope()
    assert belief_v2.confidence_for("in_scope", 0.77) == 0.77


def test_calibration_replaces_confidence_only_when_enabled(monkeypatch):
    monkeypatch.setattr(config, "BELIEFDB_V2_CALIBRATE", True)
    assert belief_v2.confidence_for("unclear", 0.99) == belief_v2.DEFAULT_CALIBRATION["unclear"]
    assert belief_v2.parses_scope()


def test_unstructured_entries_are_deduplicated_ordered_and_hide_when_resolved():
    s = make_state()
    add(s, "second", at="2026-02-01T00:00:00Z")
    add(s, "first", at="2026-01-01T00:00:00Z")
    add(s, "first", at="2026-01-01T00:00:00Z")
    shown = belief_v2.unstructured_for_prompt(s)
    assert [e["text"] for e in shown] == ["first", "second"]
    next(e for e in s["unstructured"] if e["text"] == "first")["resolved"] = True
    assert [e["text"] for e in belief_v2.unstructured_for_prompt(s)] == ["second"]


def test_vague_needs_a_model_and_lists_each_aligned_action_once():
    s = make_state()
    add(s)
    assert belief_v2.pending_vague(s, [], {}) == []
    items = belief_v2.pending_vague(s, ["lift", "lift2", "drop"], {"lift": "pick-up", "lift2": "pick-up"})
    assert len(items) == 1 and items[0]["subjects"] == ["pick-up", "drop"] and items[0]["relation"] == "forbids"
    q = belief_v2.build_vague_question(items[0])
    assert q.multi and q.kind == "vague" and q.options[-1] == "0) none of these"


def test_vague_answer_creates_clarified_beliefs_and_resolves_entry(fake_db, monkeypatch):
    s = make_state()
    add(s)
    item = belief_v2.pending_vague(s, ["pick-up", "drop"], {})[0]
    ingested = []
    project = {"beliefdb": s}
    fx = belief_v2.Effects(Paths(), project, lambda paths, claims, **kw: ingested.append((claims, kw)))
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("1"), max_questions=3, effects=fx)
    (out,) = d.generate("dom", [], vague_items=[item])
    assert out.outcome == "VAGUE_CLARIFIED" and out.claims == (("pick-up", "forbids", "flagged"),)
    claim = ingested[0][0][0]
    assert claim.is_correction and ingested[0][1]["revision_strategy"] == "CORRECTION_GATED"
    assert s["unstructured"][0]["resolved"] is True and belief_v2.unstructured_for_prompt(s) == []


def test_vague_answer_none_resolves_without_beliefs(fake_db):
    s = make_state()
    add(s)
    item = belief_v2.pending_vague(s, ["pick-up"], {})[0]
    fx = belief_v2.Effects(Paths(), {"beliefdb": s}, lambda *a, **k: pytest.fail("must not ingest"))
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("0"), max_questions=3, effects=fx)
    (out,) = d.generate("dom", [], vague_items=[item])
    assert out.outcome == "VAGUE_NONE" and out.claims == () and s["unstructured"][0]["resolved"]


def test_vague_unparseable_answer_is_not_resolved():
    s = make_state()
    add(s)
    item = belief_v2.pending_vague(s, ["pick-up"], {})[0]
    fx = belief_v2.Effects(Paths(), {"beliefdb": s}, lambda *a, **k: None)
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("hmm"), max_questions=3, effects=fx)
    out = d.generate("dom", [], vague_items=[item])
    assert not s["unstructured"][0]["resolved"] and all(o.claims == () for o in out)


def belief(i, subject="pick-up", relation="forbids", value="marked", grounded=None, session="old", conf=0.9):
    return {"id": i, "subject": subject, "relation": relation, "value": value, "groundedAt": grounded,
            "conversationId": session, "confidence": conf, "sourceStatement": "stmt"}


def test_verify_picks_adopted_or_unclear_unverified_history_beliefs_only():
    ctx = {"humanModelBeliefs": [belief("a"), belief("b", value="flagged"), belief("c", grounded="t"),
                                 belief("d", session="current"), belief("e", value="other")],
           "agentWorldBeliefs": [{"subject": "pick-up", "relation": "forbids", "value": "marked"}]}
    s = {"belief_meta": {"pick-up|forbids|flagged": {"category": "unclear"}}}
    items = belief_v2.pending_verify(s, ctx, {"marked", "flagged"})
    assert [(i["belief_id"], i["reason"]) for i in items] == [("b", "unclear_scope"), ("a", "adopted_by_model")]


def test_verify_yes_grounds_and_no_ingests_correction(fake_db):
    item = {"belief_id": "a", "subject": "pick-up", "relation": "forbids", "value": "marked", "statement": "stmt"}
    ingested = []
    fx = belief_v2.Effects(Paths(), {"beliefdb": {}}, lambda paths, claims, **kw: ingested.append(claims))
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("1"), max_questions=3, effects=fx)
    (out,) = d.generate("dom", [], verify_items=[item])
    assert out.outcome == "BELIEF_CONFIRMED" and ("ground_belief", {"belief_id": "a", "confidence": 0.97 + 0.01}) in fake_db.calls
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("2"), max_questions=3, effects=fx)
    (out,) = d.generate("dom", [], verify_items=[item])
    assert out.outcome == "BELIEF_REFUTED" and out.claims == (("pick-up", "does_not_forbid", "marked"),)
    assert ingested[0][0].relation == "does_not_forbid" and ingested[0][0].is_correction


def test_verify_not_sure_is_unanswered(fake_db):
    item = {"belief_id": "a", "subject": "pick-up", "relation": "forbids", "value": "marked", "statement": "stmt"}
    fx = belief_v2.Effects(Paths(), {"beliefdb": {}}, lambda *a, **k: pytest.fail("no ingest"))
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=ScriptedResponder("3"), max_questions=3, effects=fx)
    out = d.generate("dom", [], verify_items=[item])
    assert all(o.outcome not in ("BELIEF_CONFIRMED", "BELIEF_REFUTED") for o in out)


def test_question_budget_is_shared_and_vague_comes_before_verify(fake_db):
    s = make_state()
    add(s)
    vague = belief_v2.pending_vague(s, ["pick-up"], {})[0]
    verify = {"belief_id": "a", "subject": "pick-up", "relation": "forbids", "value": "marked", "statement": "stmt"}
    fx = belief_v2.Effects(Paths(), {"beliefdb": s}, lambda *a, **k: None)
    r = ScriptedResponder("1", "1")
    d = GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=r, max_questions=1, effects=fx)
    d.generate("dom", [], vague_items=[vague], verify_items=[verify])
    assert [q.kind for q in r.questions] == ["vague"]
