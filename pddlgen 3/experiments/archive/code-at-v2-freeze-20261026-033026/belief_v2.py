"""BeliefDB v2: fixes for the weaknesses diagnosed in confirm-20261025.

Every behaviour is behind a switch in config (BELIEFDB_V2_*); all switches off reproduces v1.

  HYBRID     a statement about this domain that yields no usable belief is passed to the generator
             verbatim, so BeliefDB can never know less than a plain transcript about it (S9).
  SCOPE      the extractor labels each statement this_domain / other_system / unrelated / unclear;
             other_system and unrelated statements never become beliefs about this domain (S12).
  VAGUE      once a model exists, ask which of its actions a vague statement restricts (S9).
  VERIFY     ask the user to verify unverified beliefs the model has already adopted (or whose scope
             is unclear): divergence detection cannot see an error the model shares with a belief (S12).
  REVISION   a confirmation supersedes a contradicting belief (BeliefDB `supersede`), instead of
             being kept aside as a conflict (S12, 2 of 25 runs).
  CALIBRATE  confidence values come from a frozen table per evidence category
             (experiments/belief_calibration_v2.json), fit on development data only.
  SELECT     among candidate models tied on the selection problems, prefer the one that agrees with
             more of the user's active beliefs (confidence-weighted). Without it the tie goes to the
             preserved parent, so what was learned after round 1 could never reach the final model.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import beliefdb_client
import config
from interfaces import Claim, ClarificationQuestion
from relation_registry import describe, paired_relation

CALIBRATION_FILE = config.ROOT / "experiments" / "belief_calibration_v2.json"
DEFAULT_CALIBRATION = {"in_scope": 0.90, "unclear": 0.60, "verified": 0.98, "clarified": 0.97}
TRUSTED_SESSIONS = (None, "current", "clarification")   # the query itself and answers given in dialogue


def enabled(flag: str) -> bool:
    return bool(getattr(config, f"BELIEFDB_V2_{flag}", False))


def parses_scope() -> bool:
    """Any v2 behaviour that needs the richer statement analysis."""
    return any(enabled(f) for f in ("HYBRID", "SCOPE", "VAGUE", "VERIFY", "CALIBRATE"))


def calibration() -> dict[str, float]:
    if CALIBRATION_FILE.exists():
        return {**DEFAULT_CALIBRATION, **json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))["confidence"]}
    return dict(DEFAULT_CALIBRATION)


def confidence_for(category: str, fallback: float) -> float:
    """Frozen per-category confidence when CALIBRATE is on, else the extractor's own value."""
    return calibration()[category] if enabled("CALIBRATE") else fallback


def with_confidence(claim: Claim, confidence: float) -> Claim:
    return Claim(claim.subject, claim.relation, claim.object, confidence, claim.is_correction)


def triple(b: dict[str, Any]) -> tuple[str, str, str]:
    return (b.get("subject"), b.get("relation"), b.get("value"))


def _who(subject: str | None) -> str:
    return f"action '{subject}' " if subject else ""


def _short(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


# ------------------------------------------------------------------ per-run state (project['beliefdb'])
def register_belief_meta(state: dict[str, Any], claims: list[Claim], category: str, session: str | None) -> None:
    meta = state.setdefault("belief_meta", {})
    for c in claims:
        meta["|".join((c.subject, c.relation, c.object))] = {"category": category, "session": session}


def add_unstructured(state: dict[str, Any], *, text: str, observed_at: str | None, session: str | None,
                     predicates: tuple[str, ...], hint: str) -> None:
    entries = state.setdefault("unstructured", [])
    if any(e["text"] == text for e in entries):
        return
    entries.append({"id": _short(text), "text": text, "observed_at": observed_at, "session": session,
                    "predicates": list(predicates), "hint": hint, "resolved_predicates": [], "resolved": False})


def unstructured_for_prompt(state: dict[str, Any]) -> list[dict[str, str]]:
    """Unresolved statements the generator should read verbatim (hybrid fallback), oldest first."""
    items = [e for e in state.get("unstructured", []) if not e["resolved"]]
    items.sort(key=lambda e: e.get("observed_at") or "")
    return [{"text": e["text"], "date": (e.get("observed_at") or "")[:10]} for e in items]


# ------------------------------------------------------------------ vague statements
def pending_vague(state: dict[str, Any], model_actions: list[str], alignment: dict[str, str]) -> list[dict[str, Any]]:
    """One item per (vague statement, mentioned predicate) once a model gives the action inventory."""
    if not model_actions:
        return []
    subjects: list[str] = []
    for a in model_actions:
        s = alignment.get(a, a)
        if s not in subjects:
            subjects.append(s)
    items = []
    for e in state.get("unstructured", []):
        for predicate in e["predicates"]:
            if e["resolved"] or predicate in e["resolved_predicates"]:
                continue
            items.append({"entry_id": e["id"], "statement": e["text"], "predicate": predicate,
                          "relation": "requires" if e["hint"] == "requires" else "forbids", "subjects": subjects})
    return items


def build_vague_question(item: dict[str, Any]) -> ClarificationQuestion:
    rel, pred = item["relation"], item["predicate"]
    meaning = (f"must NOT be done when a '{pred}' object is involved" if rel == "forbids"
               else f"needs '{pred}' to hold beforehand")
    options = tuple(f"{i}) {s}" for i, s in enumerate(item["subjects"], start=1))
    return ClarificationQuestion(
        act_id=item["entry_id"], act_type="VAGUE", utterance="",
        question=(f"Earlier you said: “{item['statement']}” Which of these actions {meaning}? "
                  "Reply with every number that applies, separated by commas, or 0 if none of them."),
        options=options + ("0) none of these",), subject=item["entry_id"], agent_relation="vague", agent_value=pred,
        human_relation=None, human_value=None,
        option_claims=tuple((s, rel, pred) for s in item["subjects"]), kind="vague", multi=True,
    )


# ------------------------------------------------------------------ verification of unverified beliefs
def pending_verify(state: dict[str, Any], context: dict[str, Any], domain_predicates: set[str]) -> list[dict[str, Any]]:
    """Active, unverified beliefs taken from the user's earlier statements that the model has already
    adopted (so no divergence will ever be raised about them) or whose scope was unclear."""
    agent = {triple(b) for b in context.get("agentWorldBeliefs") or []}
    meta = state.get("belief_meta", {})
    items = []
    for b in context.get("humanModelBeliefs") or []:
        if b.get("groundedAt") or b.get("conversationId") in TRUSTED_SESSIONS:
            continue
        if b.get("value") not in domain_predicates or not paired_relation(b.get("relation") or ""):
            continue
        unclear = meta.get("|".join(map(str, triple(b))), {}).get("category") == "unclear"
        adopted = triple(b) in agent
        if unclear or adopted:
            items.append({"belief_id": b["id"], "subject": b.get("subject"), "relation": b["relation"], "value": b["value"],
                          "statement": b.get("sourceStatement") or "", "confidence": b.get("confidence", 0.0),
                          "reason": "unclear_scope" if unclear else "adopted_by_model", "priority": 0 if unclear else 1})
    items.sort(key=lambda i: (i["priority"], i["confidence"]))
    return items


def build_verify_question(item: dict[str, Any]) -> ClarificationQuestion | None:
    rel, val, subj = item["relation"], item["value"], item["subject"]
    negation = paired_relation(rel)
    if not negation:
        return None
    return ClarificationQuestion(
        act_id=item["belief_id"], act_type="VERIFY", utterance="",
        question=f"Earlier you said: “{item['statement']}” Is it right that {_who(subj)}{describe(rel, val)}?",
        options=(f"1) Yes: {_who(subj)}{describe(rel, val)}", f"2) No: {_who(subj)}{describe(negation, val)}", "3) Not sure"),
        subject=subj, agent_relation=rel, agent_value=val, human_relation=None, human_value=None,
        option_claims=((rel, val), (negation, val), None), kind="verify",
    )


# ------------------------------------------------------------------ side effects of the answers
class Effects:
    """Turns answers to verify / vague questions into BeliefDB updates."""

    def __init__(self, paths, project: dict[str, Any], ingest: Callable[..., None]):
        self._paths, self._project, self._ingest = paths, project, ingest

    @property
    def state(self) -> dict[str, Any]:
        return self._project.setdefault("beliefdb", {})

    def _active(self) -> list[dict[str, Any]]:
        return (beliefdb_client.grounded_context(self._paths.name) or {}).get("humanModelBeliefs") or []

    def _ground_triple(self, claim: tuple[str, str, str]) -> bool:
        for b in self._active():
            if triple(b) == claim and not b.get("groundedAt"):
                beliefdb_client.ground_belief(b["id"], calibration_value("verified"))
                return True
        return False

    def confirm(self, item: dict[str, Any]) -> tuple[tuple[str, str, str], ...]:
        beliefdb_client.ground_belief(item["belief_id"], calibration_value("verified"))
        return ((item["subject"], item["relation"], item["value"]),)

    def refute(self, item: dict[str, Any]) -> tuple[tuple[str, str, str], ...]:
        negation = paired_relation(item["relation"])
        claim = Claim(item["subject"], negation, item["value"], calibration_value("verified"), is_correction=True)
        self._ingest(self._paths, [claim], perspective="HUMAN_MODEL", belief_type="FACT",
                     source_statement=f"The user said this is not so: “{item['statement']}”",
                     source_label="verify_refuted", session_id="clarification", revision_strategy="CORRECTION_GATED")
        self._ground_triple((item["subject"], negation, item["value"]))
        return ((item["subject"], negation, item["value"]),)

    def apply_vague(self, item: dict[str, Any], chosen: list[tuple[str, str, str]]) -> tuple[tuple[str, str, str], ...]:
        entry = next(e for e in self.state.get("unstructured", []) if e["id"] == item["entry_id"])
        entry["resolved_predicates"].append(item["predicate"])
        if set(entry["predicates"]) <= set(entry["resolved_predicates"]):
            entry["resolved"] = True       # no longer needs the verbatim fallback
        if not chosen:
            return ()
        claims = [Claim(s, r, o, calibration_value("clarified"), is_correction=True) for s, r, o in chosen]
        self._ingest(self._paths, claims, perspective="HUMAN_MODEL", belief_type="FACT",
                     source_statement=f"The user clarified “{item['statement']}”: " +
                                      "; ".join(f"{_who(s)}{describe(r, o)}" for s, r, o in chosen),
                     source_label="vague_clarified", session_id="clarification", revision_strategy="CORRECTION_GATED")
        for claim in chosen:
            self._ground_triple(claim)
        return tuple(chosen)


def consistency(beliefs: list[dict[str, Any]], held: set[tuple[str, str, str]]) -> float:
    """Confidence-weighted agreement of one model's closed-world claims with the user's beliefs:
    +confidence when the model holds the belief, -confidence when it holds the opposite."""
    score = 0.0
    for b in beliefs:
        negation = paired_relation(b.get("relation") or "")
        if not negation:
            continue
        weight = float(b.get("confidence") or 0.0)
        if triple(b) in held:
            score += weight
        elif (b.get("subject"), negation, b.get("value")) in held:
            score -= weight
    return round(score, 4)


def calibration_value(category: str) -> float:
    """Confidence recorded for verified/clarified beliefs (the frozen table when CALIBRATE is on)."""
    return calibration()[category] if enabled("CALIBRATE") else DEFAULT_CALIBRATION[category]
