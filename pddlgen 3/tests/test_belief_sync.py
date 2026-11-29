from __future__ import annotations

import pytest

from conftest import SAMPLE_DOMAIN

import config
import main as pipeline
from interfaces import Claim, ClarificationOutcome
from storage import candidate_file, initialize_project


class RecordingParser:
    def __init__(self, claims=None) -> None:
        self.calls: list[tuple[str, object]] = []
        self.claims = claims if claims is not None else [Claim("pick-up", "requires", "clear", 0.9)]

    def parse(self, text, vocabulary=None):
        self.calls.append((text, vocabulary))
        return self.claims


@pytest.fixture
def domain(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BELIEFDB_ENABLED", True)
    monkeypatch.setattr(config, "DOMAINS_DIR", tmp_path / "Domains")
    monkeypatch.setattr(pipeline, "_relations_declared", False)
    paths = config.for_domain("bw-test")
    project = initialize_project(paths, "Cranes move blocks. Only clear blocks can be lifted.")
    (paths.testcase_dir / "P1.pddl").write_text(
        "(define (problem p) (:domain d) (:objects a - block) (:init (clear a) (fragile a)) (:goal (clear a)))",
        encoding="utf-8",
    )
    return paths, project


def accuracy_choosing(label: str) -> dict:
    return {"selection": {"chosen": [label, "C2"]}}


def write_round_model(paths, round_number: int, label: str, text: str) -> None:
    path = candidate_file(paths, round_number, label)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_statement_is_stored_with_its_session_time_and_correction_gating(fake_db, domain):
    paths, project = domain
    parser = RecordingParser([Claim("stack", "forbids", "fragile", 0.9, is_correction=True)])
    claims = pipeline.record_human_statement(
        paths, project, parser, "Correction: nothing goes on fragile blocks.",
        source_label="history", session_id="s2", observed_at="2026-10-12T09:00:00Z",
    )
    assert claims and claims[0].is_correction
    # Before any model exists the vocabulary already holds the test-case predicates.
    vocabulary = parser.calls[0][1]
    assert "fragile" in vocabulary.predicates
    perspective, sent = fake_db.of("ingest")[0]
    assert perspective == "HUMAN_MODEL"
    assert sent[0]["observedAt"] == "2026-10-12T09:00:00Z"
    assert sent[0]["conversationId"] == "s2"
    assert sent[0]["correction"] is True
    assert sent[0]["revisionStrategy"] == "CORRECTION_GATED"


def test_parser_is_offered_the_humans_existing_activity_names(fake_db, domain):
    paths, project = domain
    fake_db.context["humanModelBeliefs"] = [
        {"subject": "lift", "relation": "requires", "value": "clear", "confidence": 0.9},
    ]
    parser = RecordingParser()
    pipeline.record_human_statement(paths, project, parser, "Lifting needs an empty hand.", source_label="s")
    assert "lift" in parser.calls[0][1].actions


def test_agent_world_snapshot_is_aligned_to_human_activities(fake_db, domain, monkeypatch):
    paths, project = domain
    fake_db.context["humanModelBeliefs"] = [
        {"subject": "lift", "relation": "requires", "value": "clear", "confidence": 0.9},
    ]
    monkeypatch.setattr(pipeline, "make_client", lambda: None)
    monkeypatch.setattr(pipeline, "align_actions", lambda client, actions, subjects: {"pick-up": "lift"})
    write_round_model(paths, 1, "C1", SAMPLE_DOMAIN)
    pipeline.sync_agent_world(paths, project, 1, accuracy_choosing("C1"))

    assert fake_db.of("retire") == [("bw-test", "AGENT_WORLD", True)]
    perspective, claims = fake_db.of("ingest")[0]
    assert perspective == "AGENT_WORLD"
    assert {c["subject"] for c in claims} == {"lift", "put-down"}
    assert all(c["beliefType"] == "HYPOTHETICAL" for c in claims)
    assert project["beliefdb"]["alignment"] == {"pick-up": "lift"}
    assert project["beliefdb"]["selected_model_file"].endswith("C1.domain.pddl")


def test_answer_followup_logs_whether_the_next_model_follows_it(fake_db, domain):
    paths, project = domain
    project["beliefdb"] = {"answered": [
        {"key": "k", "round_answered": 2, "subject": "pick-up", "relation": "forbids", "value": "heavy"},
        {"key": "k2", "round_answered": 2, "subject": "pick-up", "relation": "requires", "value": "clear"},
    ]}
    write_round_model(paths, 2, "C1", SAMPLE_DOMAIN)
    pipeline.sync_agent_world(paths, project, 2, accuracy_choosing("C1"))
    followed = {a["key"]: a["followed_by_round"]["2"] for a in project["beliefdb"]["answered"]}
    assert followed == {"k": True, "k2": False}


def test_retrieval_keeps_only_domain_relevant_beliefs():
    context = {
        "humanModelBeliefs": [
            {"id": "1", "subject": "stack", "relation": "forbids", "value": "fragile", "conversationId": "s1"},
            {"id": "2", "subject": "forklift", "relation": "requires", "value": "charged", "conversationId": "s1"},
        ],
        "openHumanConflicts": [],
    }
    filtered, decisions = pipeline.retrieve_relevant(context, ("fragile", "clear"))
    assert [b["id"] for b in filtered["humanModelBeliefs"]] == ["1"]
    assert {d["belief_id"]: d["retrieved"] for d in decisions} == {"1": True, "2": False}


def test_answered_claim_reads_each_outcome_kind():
    corrected = ClarificationOutcome("a", "HUMAN_CORRECTED", "s", corrected_relation="requires",
                                     corrected_value="clear", question_key="divergence|pick-up|does_not_require|clear")
    confirmed = ClarificationOutcome("a", "HUMAN_CONFIRMED", "1", question_key="divergence|pick-up|adds|holding")
    resolved = ClarificationOutcome("c", "CONFLICT_RESOLVED", "1", corrected_relation="forbids",
                                    corrected_value="sealed", question_key="conflict|stack|forbids|sealed", kind="conflict")
    unsure = ClarificationOutcome("a", "HUMAN_UNSURE", "3", question_key="divergence|x|y|z")
    assert pipeline._answered_claim(corrected) == ("pick-up", "requires", "clear")
    assert pipeline._answered_claim(confirmed) == ("pick-up", "adds", "holding")
    assert pipeline._answered_claim(resolved) == ("stack", "forbids", "sealed")
    assert pipeline._answered_claim(unsure) is None


def test_disabled_beliefdb_touches_nothing(fake_db, domain, monkeypatch):
    paths, project = domain
    monkeypatch.setattr(config, "BELIEFDB_ENABLED", False)
    write_round_model(paths, 1, "C1", SAMPLE_DOMAIN)
    pipeline.sync_agent_world(paths, project, 1, accuracy_choosing("C1"))
    assert pipeline.record_human_statement(paths, project, RecordingParser(), "x", source_label="s") is None
    assert pipeline.ground_before_round(paths, 2, project) is None
    assert fake_db.calls == []


def test_ground_before_round_chain_question_answer_verified_update(fake_db, domain, monkeypatch):
    """conflict/divergence -> question -> answer -> belief update verified in BeliefDB."""
    paths, project = domain
    monkeypatch.setattr(pipeline, "make_client", lambda: None)
    monkeypatch.setattr(pipeline, "GeminiBeliefParser", lambda client: RecordingParser())
    divergence = {
        "id": "d1", "relation": "does_not_require", "agentSubject": "pick-up",
        "agentRelation": "does_not_require", "agentValue": "clear",
        "humanRelation": "requires", "humanValue": "clear", "reason": "r",
    }
    fake_db.context = {"agentWorldBeliefs": [], "humanModelBeliefs": [], "openDivergences": [divergence],
                       "openHumanConflicts": []}
    fake_db.acts = [{"id": "a1", "divergenceId": "d1", "actType": "TELL", "netUtility": 0.1,
                     "status": "PLANNED", "utterance": "Note"}]

    class Answer2:
        def answer(self, question):
            return "2"

    def context_after_answer(entity_id):
        fake_db.calls.append(("context", entity_id))
        if fake_db.of("record_outcome"):  # BeliefDB applied the correction
            return {**fake_db.context, "openDivergences": [], "humanModelBeliefs": [
                {"id": "h", "subject": "pick-up", "relation": "requires", "value": "clear", "groundedAt": "t"}]}
        return fake_db.context

    import beliefdb_client
    monkeypatch.setattr(beliefdb_client, "grounded_context", context_after_answer)
    monkeypatch.setattr(pipeline, "CLARIFICATION_RESPONDER", Answer2())
    context = pipeline.ground_before_round(paths, 2, project)

    recorded = fake_db.of("record_outcome")[0]
    assert (recorded["outcome"], recorded["corrected_relation"]) == ("HUMAN_CORRECTED", "requires")
    assert context["openDivergences"] == []
    assert project["beliefdb"]["answered"][0]["relation"] == "requires"
    from json_utils import load_json
    events = [e for e in load_json(paths.dialogue_file, []) if e.get("event") == "beliefdb_clarification"]
    assert events[0]["belief_update_verified"] is True
    assert events[0]["answer_claim"] == ["pick-up", "requires", "clear"]


def test_collapse_keeps_the_restriction_of_a_self_contradicting_statement():
    claims = [Claim("stack", "forbids", "sealed", 0.9), Claim("stack", "does_not_forbid", "sealed", 0.9),
              Claim("stack", "requires", "clear", 0.9)]
    kept = pipeline.collapse_self_contradictions(claims)
    assert [(c.relation, c.object) for c in kept] == [("forbids", "sealed"), ("requires", "clear")]


def test_partly_corrected_statement_is_not_quoted_in_the_prompt():
    from prompt import grounded_context_section
    old = "Put-down is blocked on flagged tables; picking up from them is fine."
    context = {"humanModelBeliefs": [{"id": "1", "subject": "put-down", "relation": "forbids", "value": "flagged",
                                      "confidence": 0.9, "sourceStatement": old, "validFrom": "2026-10-09T00:00:00Z"}],
               "openHumanConflicts": [], "supersededStatements": [old]}
    filtered, _ = pipeline.retrieve_relevant(context, ("flagged",))
    section = grounded_context_section({**filtered, "agentWorldBeliefs": [], "openDivergences": []})
    assert "picking up from them is fine" not in section
    assert "put-down' requires 'flagged' to be false" in section


def test_clarified_belief_is_quoted_in_the_users_own_words(fake_db, domain):
    paths, _ = domain
    user = "A sealed block must never be stacked onto another block."
    fake_db.entity_beliefs = [
        {"perspective": "HUMAN_MODEL", "subject": "stack", "relation": "forbids", "value": "sealed",
         "status": "ACTIVE", "sourceStatement": user, "conversationId": "h1", "validFrom": "2026-10-10T00:00:00Z"},
        {"perspective": "HUMAN_MODEL", "subject": "stack", "relation": "does_not_forbid", "value": "sealed",
         "status": "ARCHIVED", "sourceStatement": "Sealed blocks can be stacked.", "conversationId": "h2",
         "validFrom": "2026-10-16T00:00:00Z"},
    ]
    annotations = pipeline.statement_annotations(paths)
    clarified = {"id": "g", "subject": "stack", "relation": "forbids", "value": "sealed", "confidence": 0.9,
                 "groundedAt": "2026-10-18T00:00:00Z", "sourceStatement": "Note: based on my evidence ..."}
    filtered, _ = pipeline.retrieve_relevant({"humanModelBeliefs": [clarified], "openHumanConflicts": [],
                                              **annotations}, ("sealed",))
    assert filtered["humanModelBeliefs"][0]["sourceStatement"] == user
    assert annotations["supersededStatements"] == ["Sealed blocks can be stacked."]


def test_beliefdb_failure_during_grounding_is_recorded_as_infrastructure_error(fake_db, domain, monkeypatch):
    """A round must never silently run without BeliefDB context in the BeliefDB condition."""
    import beliefdb_client
    paths, project = domain

    def unavailable(entity_id):
        raise beliefdb_client.BeliefDbUnavailableError("BeliefDB returned 500")

    monkeypatch.setattr(beliefdb_client, "scan", unavailable)
    assert pipeline.ground_before_round(paths, 2, project) is None
    assert "without BeliefDB context" in project["beliefdb"]["infra_errors"][0]["error"]
