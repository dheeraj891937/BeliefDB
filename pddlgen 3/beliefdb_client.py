"""Thin HTTP client for the BeliefDB grounding integration.

Every function here is a plain wrapper around one BeliefDB REST endpoint --
no retry/caching logic, matching the project's existing gemini_client.py
style. Network errors of any kind collapse into BeliefDbUnavailableError so
callers can catch one type when config.BELIEFDB_ENABLED fallback logic
applies.
"""

from __future__ import annotations

from typing import Any

import requests

import config


class BeliefDbUnavailableError(RuntimeError):
    """BeliefDB could not be reached, or returned an error response."""


def _base_url() -> str:
    return config.BELIEFDB_BASE_URL.rstrip("/")


_dev_token: str | None = None


def _auth_headers() -> dict[str, str]:
    """Bearer token for a security-enabled BeliefDB. BELIEFDB_TOKEN wins; otherwise,
    if BELIEFDB_DEV_TOKEN_SUBJECT is set, one token is fetched from BeliefDB's
    development endpoint and reused for the rest of the process. With neither set
    no header is sent (BeliefDB's default, security disabled)."""
    global _dev_token
    if config.BELIEFDB_TOKEN:
        return {"Authorization": f"Bearer {config.BELIEFDB_TOKEN}"}
    if not config.BELIEFDB_DEV_TOKEN_SUBJECT:
        return {}
    if _dev_token is None:
        url = f"{_base_url()}/api/v1/auth/dev-token"
        try:
            response = requests.post(
                url,
                json={"subject": config.BELIEFDB_DEV_TOKEN_SUBJECT, "ttlMinutes": 1440},
                timeout=config.BELIEFDB_REQUEST_TIMEOUT,
            )
        except requests.RequestException as exc:
            raise BeliefDbUnavailableError(f"Could not reach BeliefDB at {url}: {exc}") from exc
        if not response.ok:
            raise BeliefDbUnavailableError(
                f"BeliefDB returned {response.status_code} for POST {url}: {response.text}"
            )
        _dev_token = response.json()["token"]
    return {"Authorization": f"Bearer {_dev_token}"}


def _request(
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> Any:
    url = f"{_base_url()}{path}"
    headers = _auth_headers()
    try:
        response = requests.request(
            method, url, json=json_body, params=params, headers=headers,
            timeout=config.BELIEFDB_REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise BeliefDbUnavailableError(f"Could not reach BeliefDB at {url}: {exc}") from exc
    if not response.ok:
        raise BeliefDbUnavailableError(
            f"BeliefDB returned {response.status_code} for {method} {url}: {response.text}"
        )
    if not response.content:
        return None
    return response.json()


def _post(path: str, json_body: dict[str, Any]) -> Any:
    return _request("POST", path, json_body=json_body)


def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    return _request("GET", path, params=params)


def _put(path: str, json_body: dict[str, Any]) -> Any:
    return _request("PUT", path, json_body=json_body)


def ingest_structured_beliefs(claims: list[dict[str, Any]], perspective: str) -> dict[str, Any]:
    """POST /api/v1/beliefs/ingest/structured/batch.

    `claims` items must already match StructuredIngestBeliefRequest's shape
    (entityId, subject, relation, value, confidence, sourceStatement, ...) --
    see belief_parser.claims_to_structured_ingest. `perspective` is stamped
    onto every claim here so callers don't have to repeat it per claim.
    """
    if not claims:
        return {"requested": 0, "succeeded": 0, "results": []}
    body = {
        "beliefs": [
            {**claim, "perspective": perspective}
            for claim in claims
        ]
    }
    return _post("/api/v1/beliefs/ingest/structured/batch", body)


def scan(entity_id: str) -> list[dict[str, Any]]:
    return _post(f"/api/v1/grounding/scan/{entity_id}", {}) or []


def grounded_context(entity_id: str) -> dict[str, Any]:
    return _get(f"/api/v1/grounding/context/{entity_id}")


def plan(entity_id: str) -> list[dict[str, Any]]:
    return _post(f"/api/v1/grounding/plan/{entity_id}", {}) or []


def list_acts(entity_id: str) -> list[dict[str, Any]]:
    """GET /api/v1/grounding/acts -- every act ever planned for the entity, including
    ones from earlier rounds still awaiting an outcome (status PLANNED)."""
    return _get("/api/v1/grounding/acts", {"entityId": entity_id}) or []


def record_outcome(
    act_id: str,
    outcome: str,
    statement: str | None,
    *,
    corrected_relation: str | None = None,
    corrected_value: str | None = None,
    supersede: bool = False,
) -> dict[str, Any]:
    """POST /api/v1/grounding/acts/{id}/outcome. For HUMAN_CORRECTED, passing
    corrected_relation/corrected_value stores that structured belief instead of
    using the free-text statement as the corrected value."""
    body: dict[str, Any] = {"outcome": outcome, "statement": statement}
    if corrected_value is not None:
        body["correctedRelation"] = corrected_relation
        body["correctedValue"] = corrected_value
    if supersede:
        body["supersede"] = True
    return _post(f"/api/v1/grounding/acts/{act_id}/outcome", body)


def resolve_conflict(conflict_id: str, winning_belief_id: str, reason: str) -> dict[str, Any]:
    """POST /api/v1/beliefs/conflicts/{id}/resolve -- the human said which of two
    contradicting statements holds: the winner becomes ACTIVE, the other ARCHIVED."""
    return _post(
        f"/api/v1/beliefs/conflicts/{conflict_id}/resolve",
        {"winningBeliefId": winning_belief_id, "reason": reason},
    )


def ground_belief(belief_id: str, confidence: float | None = None) -> dict[str, Any]:
    """POST /api/v1/grounding/beliefs/{id}/ground -- the human verified this belief."""
    return _post(f"/api/v1/grounding/beliefs/{belief_id}/ground", {"confidence": confidence})


def retire(entity_id: str, perspective: str, *, ungrounded_only: bool) -> int:
    """POST /api/v1/grounding/retire/{entity} -- archives the entity's active beliefs in
    one perspective (optionally sparing ones already grounded with the human)."""
    result = _request(
        "POST",
        f"/api/v1/grounding/retire/{entity_id}",
        params={"perspective": perspective, "ungroundedOnly": str(ungrounded_only).lower()},
    )
    return int((result or {}).get("retired", 0))


def declare_relation(relation: str, *, exclusive: bool, paired_relation: str | None = None) -> dict[str, Any]:
    """PUT /api/v1/relations/{relation} -- declares a relation's semantics
    independently of any belief ever being ingested about it."""
    return _put(f"/api/v1/relations/{relation}", {"exclusive": exclusive, "pairedRelation": paired_relation})


class BeliefDbGroundingProvider:
    """GroundingProvider implementation backed by BeliefDB's grounded-context endpoint."""

    def get_context(self, entity_id: str) -> dict[str, Any]:
        return grounded_context(entity_id)
