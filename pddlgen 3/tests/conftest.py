"""Shared fixtures. Tests never call Gemini or a real BeliefDB: the BeliefDB HTTP
client is replaced by FakeBeliefDb, which records every call."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# A crane blocksworld model in the shape Gemini generates (one line, no comments).
SAMPLE_DOMAIN = """
; selected model
(define (domain crane-domain)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table)
  (:predicates (clear ?b - block) (handempty ?c - crane) (heavy ?b - block)
               (on ?b1 - block ?b2 - block) (holding ?c - crane ?b - block))
  (:action pick-up
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (on ?b1 ?b2)) (clear ?b2) (not (handempty ?c)) (holding ?c ?b1)))
  (:action put-down
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2))
    :effect (and (not (holding ?c ?b1)) (handempty ?c) (on ?b1 ?b2) (not (clear ?b2)))))
"""


class FakeBeliefDb:
    """Stands in for the beliefdb_client module functions."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []
        self.acts: list[dict[str, Any]] = []
        self.context: dict[str, Any] = {
            "agentWorldBeliefs": [], "humanModelBeliefs": [], "openDivergences": [], "openHumanConflicts": [],
        }
        self.scan_result: list[dict[str, Any]] = []
        self.entity_beliefs: list[dict[str, Any]] = []  # all statuses, for /beliefs/entity

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import beliefdb_client

        monkeypatch.setattr(beliefdb_client, "plan", self.plan)
        monkeypatch.setattr(beliefdb_client, "list_acts", self.list_acts)
        monkeypatch.setattr(beliefdb_client, "record_outcome", self.record_outcome)
        monkeypatch.setattr(beliefdb_client, "ground_belief", self.ground_belief)
        monkeypatch.setattr(beliefdb_client, "retire", self.retire)
        monkeypatch.setattr(beliefdb_client, "ingest_structured_beliefs", self.ingest_structured_beliefs)
        monkeypatch.setattr(beliefdb_client, "declare_relation", self.declare_relation)
        monkeypatch.setattr(beliefdb_client, "scan", self.scan)
        monkeypatch.setattr(beliefdb_client, "grounded_context", self.grounded_context)
        monkeypatch.setattr(beliefdb_client, "resolve_conflict", self.resolve_conflict)
        monkeypatch.setattr(beliefdb_client, "_get", self.get)

    def plan(self, entity_id: str) -> list[dict[str, Any]]:
        self.calls.append(("plan", entity_id))
        return []

    def list_acts(self, entity_id: str) -> list[dict[str, Any]]:
        self.calls.append(("list_acts", entity_id))
        return list(self.acts)

    def record_outcome(self, act_id, outcome, statement, *, corrected_relation=None, corrected_value=None, supersede=False):
        self.calls.append(("record_outcome", {
            "act_id": act_id, "outcome": outcome, "statement": statement,
            "corrected_relation": corrected_relation, "corrected_value": corrected_value, "supersede": supersede,
        }))
        return {}

    def ground_belief(self, belief_id, confidence=None):
        self.calls.append(("ground_belief", {"belief_id": belief_id, "confidence": confidence}))
        return {}

    def retire(self, entity_id: str, perspective: str, *, ungrounded_only: bool) -> int:
        self.calls.append(("retire", (entity_id, perspective, ungrounded_only)))
        return 0

    def ingest_structured_beliefs(self, claims, perspective):
        self.calls.append(("ingest", (perspective, claims)))
        return {}

    def declare_relation(self, relation, *, exclusive, paired_relation=None):
        self.calls.append(("declare", (relation, exclusive, paired_relation)))
        return {}

    def scan(self, entity_id):
        self.calls.append(("scan", entity_id))
        return self.scan_result

    def grounded_context(self, entity_id):
        self.calls.append(("context", entity_id))
        return self.context

    def resolve_conflict(self, conflict_id, winning_belief_id, reason):
        self.calls.append(("resolve_conflict", (conflict_id, winning_belief_id)))
        return {}

    def get(self, path, params=None):
        self.calls.append(("get", path))
        return list(self.entity_beliefs) if path.startswith("/api/v1/beliefs/entity/") else None

    def of(self, name: str) -> list[Any]:
        return [payload for call, payload in self.calls if call == name]


@pytest.fixture
def fake_db(monkeypatch: pytest.MonkeyPatch) -> FakeBeliefDb:
    db = FakeBeliefDb()
    db.install(monkeypatch)
    return db
