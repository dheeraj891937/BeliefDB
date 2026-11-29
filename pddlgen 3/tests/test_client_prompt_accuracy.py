from __future__ import annotations

from typing import Any

import pytest
import requests

import beliefdb_client
import config
from accuracy import select_parents
from prompt import grounded_context_section


class FakeResponse:
    def __init__(self, payload: Any = None, status: int = 200) -> None:
        self._payload = payload
        self.status_code = status
        self.ok = status < 400
        self.content = b"x" if payload is not None else b""
        self.text = str(payload)

    def json(self) -> Any:
        return self._payload


@pytest.fixture
def http(monkeypatch):
    sent: list[dict[str, Any]] = []

    def fake_request(method, url, json=None, params=None, headers=None, timeout=None):
        sent.append({"method": method, "url": url, "json": json, "params": params, "headers": headers})
        return FakeResponse({"retired": 3} if "retire" in url else {})

    monkeypatch.setattr(requests, "request", fake_request)
    monkeypatch.setattr(config, "BELIEFDB_BASE_URL", "http://db")
    monkeypatch.setattr(config, "BELIEFDB_TOKEN", "")
    monkeypatch.setattr(config, "BELIEFDB_DEV_TOKEN_SUBJECT", "")
    monkeypatch.setattr(beliefdb_client, "_dev_token", None)
    return sent


def test_record_outcome_sends_structured_correction(http):
    beliefdb_client.record_outcome("a1", "HUMAN_CORRECTED", "no", corrected_relation="requires", corrected_value="clear")
    assert http[0]["json"] == {
        "outcome": "HUMAN_CORRECTED", "statement": "no",
        "correctedRelation": "requires", "correctedValue": "clear",
    }


def test_record_outcome_without_correction_keeps_old_body(http):
    beliefdb_client.record_outcome("a1", "HUMAN_UNSURE", None)
    assert http[0]["json"] == {"outcome": "HUMAN_UNSURE", "statement": None}


def test_retire_passes_perspective_and_flag(http):
    assert beliefdb_client.retire("bw", "AGENT_WORLD", ungrounded_only=True) == 3
    assert http[0]["url"] == "http://db/api/v1/grounding/retire/bw"
    assert http[0]["params"] == {"perspective": "AGENT_WORLD", "ungroundedOnly": "true"}


def test_no_auth_header_by_default(http):
    beliefdb_client.scan("bw")
    assert http[0]["headers"] == {}


def test_static_token_is_sent(http, monkeypatch):
    monkeypatch.setattr(config, "BELIEFDB_TOKEN", "abc")
    beliefdb_client.scan("bw")
    assert http[0]["headers"] == {"Authorization": "Bearer abc"}


def test_dev_token_is_fetched_once(http, monkeypatch):
    posts = []

    def fake_post(url, json=None, timeout=None):
        posts.append(json)
        return FakeResponse({"token": "dev"})

    monkeypatch.setattr(config, "BELIEFDB_DEV_TOKEN_SUBJECT", "pddlgen")
    monkeypatch.setattr(requests, "post", fake_post)
    beliefdb_client.scan("bw")
    beliefdb_client.scan("bw")
    assert posts == [{"subject": "pddlgen", "ttlMinutes": 1440}]
    assert http[1]["headers"] == {"Authorization": "Bearer dev"}


def test_unreachable_beliefdb_raises_one_error_type(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "request", boom)
    monkeypatch.setattr(config, "BELIEFDB_TOKEN", "")
    monkeypatch.setattr(config, "BELIEFDB_DEV_TOKEN_SUBJECT", "")
    with pytest.raises(beliefdb_client.BeliefDbUnavailableError):
        beliefdb_client.scan("bw")


def belief(subject, relation, value, grounded=None, confidence=0.9):
    return {"subject": subject, "relation": relation, "value": value,
            "confidence": confidence, "groundedAt": grounded, "beliefType": "FACT"}


def test_prompt_section_renders_settled_human_and_divergences():
    section = grounded_context_section({
        "agentWorldBeliefs": [
            belief("pick-up", "does_not_require", "heavy"),               # snapshot noise: omitted
            belief("pick-up", "requires", "clear", grounded="2026-10-18"),  # settled with user
        ],
        "humanModelBeliefs": [belief("put-down", "adds", "handempty")],
        "openDivergences": [{
            "agentSubject": "pick-up", "agentRelation": "does_not_require", "agentValue": "on",
            "humanRelation": "requires", "humanValue": "on", "reason": "raw reason",
        }],
    })
    assert "action 'pick-up' requires 'clear' to be true beforehand [confirmed with the user]" in section
    assert "heavy" not in section
    assert "action 'put-down' makes 'handempty' true (confidence 0.90)" in section
    assert "the model does not require 'on' to be true, but the user says it requires 'on'" in section


def test_prompt_section_is_omitted_when_empty():
    assert grounded_context_section(None) is None
    assert grounded_context_section({
        "agentWorldBeliefs": [belief("a", "requires", "b")], "humanModelBeliefs": [], "openDivergences": [],
    }) is None


def scores(**counts: int) -> dict[str, dict[str, Any]]:
    return {
        label: {"match_count": count, "matched_testcases": [f"P{i}" for i in range(count)]}
        for label, count in counts.items()
    }


def test_tied_parent_choice_prefers_preserved_parent():
    selection = select_parents(scores(C1=3, P1=3, C2=1))
    assert selection["chosen"][0] == "P1"
