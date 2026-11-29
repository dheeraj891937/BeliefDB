"""With every BeliefDB v2 switch off, the current code must behave exactly like the archived v1 code that
produced the earlier results (experiments/archive/code-at-confirm-20261025/)."""
from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import pytest

import config
from tests.test_clarification import FakeParser, ScriptedResponder, act, divergence

ARCHIVE = Path(__file__).resolve().parents[1] / "experiments" / "archive" / "code-at-confirm-20261025"


def archived(name: str):
    spec = importlib.util.spec_from_file_location(f"v1_{name}", ARCHIVE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def v2_off(monkeypatch):
    for flag in config.BELIEFDB_V2_FLAGS:
        monkeypatch.setattr(config, f"BELIEFDB_V2_{flag}", False)


def random_candidates(rng: random.Random) -> dict:
    tests = [f"T{i}" for i in range(16)]
    labels = rng.sample(["C1", "C2", "C3", "C4", "C5", "C6", "P1", "P2"], rng.randint(2, 8))
    out = {}
    for label in labels:
        matched = [t for t in tests if rng.random() < rng.choice([0.6, 0.9, 1.0])]
        out[label] = {"match_count": len(matched), "matched_testcases": matched}
    return out


def test_parent_selection_identical_to_v1():
    import accuracy
    old = archived("accuracy")
    assert accuracy.SELECTION_TIEBREAK is None
    rng = random.Random(7)
    for _ in range(2000):
        per = random_candidates(rng)
        assert accuracy.select_parents(per) == old.select_parents(per)
        zeroed = {k: {**v, "belief_consistency": 0.0} for k, v in per.items()}
        assert accuracy.select_parents(zeroed) == old.select_parents(per)


def belief(i, subject, relation, value, conf=0.9, grounded=None, valid_from="2026-10-01T00:00:00Z", source="s"):
    return {"id": f"b{i}", "subject": subject, "relation": relation, "value": value, "confidence": conf,
            "groundedAt": grounded, "validFrom": valid_from, "sourceStatement": source, "perspective": "HUMAN_MODEL"}


def test_prompt_rendering_identical_to_v1():
    import prompt
    old = archived("prompt")
    rng = random.Random(3)
    subjects, relations, values = ["stack", "pick-up", "put-down"], ["requires", "forbids", "does_not_forbid"], ["clear", "marked", "flagged"]
    contexts = [None, {}, {"humanModelBeliefs": []}]
    for n in range(300):
        beliefs = [belief(i, rng.choice(subjects), rng.choice(relations), rng.choice(values), conf=rng.choice([0.6, 0.9, 0.97]),
                          grounded=rng.choice([None, "2026-10-02T00:00:00Z"]), source=f"statement {i % 3}")
                   for i in range(rng.randint(0, 6))]
        ctx = {"humanModelBeliefs": beliefs, "agentWorldBeliefs": [], "openDivergences": [], "openHumanConflicts": []}
        if rng.random() < 0.3 and len(beliefs) >= 2:
            ctx["openHumanConflicts"] = [{"id": "c1", "earlier": beliefs[0], "later": beliefs[1]}]
        contexts.append(ctx)
    for ctx in contexts:
        assert prompt.grounded_context_section(ctx) == old.grounded_context_section(ctx)


@pytest.mark.parametrize("answers", [("1",), ("2",), ("3",), ("", "1"), ("No.", "yes", "2")])
def test_divergence_dialogue_identical_to_v1(fake_db, answers):
    import clarification
    old = archived("clarification")

    def run(module):
        fake_db.calls.clear()
        fake_db.acts = [act("a1", "d1", net=0.1), act("a2", "d2", "CONFIRM", net=0.3), act("a3", "d3", "ASK", net=0.2)]
        responder = ScriptedResponder(*answers)
        d = module.GroundingDialogue(parser=FakeParser(), vocabulary=None, responder=responder, max_questions=2)
        outcomes = d.generate("bw", [divergence("d1"), divergence("d2"), divergence("d3")])
        calls = [(name, {k: v for k, v in body.items() if k != "supersede"}) if isinstance(body, dict) else (name, body)
                 for name, body in fake_db.calls]
        supersede = [body.get("supersede") for name, body in fake_db.calls if name == "record_outcome"]
        return ([(o.act_id, o.outcome, o.corrected_relation, o.corrected_value, o.question_key) for o in outcomes],
                [q.question for q in responder.questions], calls, supersede)

    new_out, new_q, new_calls, new_sup = run(clarification)
    old_out, old_q, old_calls, old_sup = run(old)
    assert (new_out, new_q, new_calls) == (old_out, old_q, old_calls)
    assert all(s is False for s in new_sup)          # v2 REVISION off: legacy (non-superseding) outcomes
