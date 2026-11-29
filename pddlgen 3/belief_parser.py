"""LLM-based Belief Parser: turns free text into structured atomic claims.

Implements the BeliefParser Protocol from interfaces.py -- swappable for a
future rule-based or fine-tuned parser without touching any call site.
Extraction only: never decides relation exclusivity/pairing, which is
BeliefDB's own responsibility (see RelationMetadataService on that side).
"""

from __future__ import annotations

from typing import Any

from google import genai
from google.genai import types

import config
from gemini_client import metadata_from_response, parse_json_response, with_wait_messages
from interfaces import Claim, StatementParse
from prompt import (
    BELIEF_PARSER_SYSTEM_PROMPT,
    BELIEF_PARSER_VOCAB_SYSTEM_PROMPT,
    belief_parser_user_prompt,
    belief_parser_vocab_user_prompt,
    BELIEF_PARSER_V2_SYSTEM_PROMPT,
    belief_parser_v2_user_prompt,
    ACTION_ALIGNMENT_SYSTEM_PROMPT,
    action_alignment_user_prompt,
)
from relation_registry import ALL_RELATIONS, DomainVocabulary


def belief_claim_schema(relations: tuple[str, ...] | None = None) -> dict[str, Any]:
    relation_schema: dict[str, Any] = {"type": "string"}
    if relations:
        relation_schema["enum"] = list(relations)
    return {
        "type": "object",
        "properties": {
            "claims": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string"},
                        "relation": relation_schema,
                        "object": {"type": "string"},
                        "confidence": {"type": "number"},
                        "is_correction": {"type": "boolean"},
                    },
                    "required": ["subject", "relation", "object", "confidence"],
                },
            }
        },
        "required": ["claims"],
    }


def parse_claims(
    client: genai.Client,
    text: str,
    vocabulary: DomainVocabulary | None = None,
) -> tuple[list[Claim], dict[str, Any]]:
    """One Gemini call, following the exact structured-output pattern used by
    gemini_client.generate_candidates. With a vocabulary, subjects/objects are
    steered to the current model's action/predicate names and relations are
    restricted to relation_registry.ALL_RELATIONS, so the claims can be compared
    with the AGENT_WORLD snapshot; without one, extraction is free-form."""
    if vocabulary is not None and vocabulary.predicates:
        system_prompt = BELIEF_PARSER_VOCAB_SYSTEM_PROMPT
        user_prompt = belief_parser_vocab_user_prompt(
            text=text, actions=list(vocabulary.actions), predicates=list(vocabulary.predicates)
        )
        schema = belief_claim_schema(ALL_RELATIONS)
    else:
        system_prompt = BELIEF_PARSER_SYSTEM_PROMPT
        user_prompt = belief_parser_user_prompt(text=text)
        schema = belief_claim_schema()

    def request() -> Any:
        return client.models.generate_content(
            model=config.MODEL_NAME,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.0,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )

    response = with_wait_messages(request, doing="parsing text into structured beliefs")
    payload = parse_json_response(response)
    raw_claims = payload.get("claims", [])
    if not isinstance(raw_claims, list):
        raise RuntimeError("Gemini returned a non-list claims field.")
    claims = [
        Claim(
            subject=str(claim["subject"]).strip().lower(),
            relation=str(claim["relation"]).strip().lower(),
            object=str(claim["object"]).strip().lower(),
            confidence=min(1.0, max(0.0, float(claim["confidence"]))),
            is_correction=bool(claim.get("is_correction", False)),
        )
        for claim in raw_claims
        if claim.get("subject") and claim.get("relation") and claim.get("object")
    ]
    return claims, metadata_from_response(response)


def statement_schema(relations: tuple[str, ...]) -> dict[str, Any]:
    claim = belief_claim_schema(relations)["properties"]["claims"]
    return {
        "type": "object",
        "properties": {
            "scope": {"type": "string", "enum": ["this_domain", "other_system", "unrelated", "unclear"]},
            "domain_relevant": {"type": "boolean"},
            "mentioned_predicates": {"type": "array", "items": {"type": "string"}},
            "relation_hint": {"type": "string", "enum": ["forbids", "requires", "unknown"]},
            "claims": claim,
        },
        "required": ["scope", "domain_relevant", "mentioned_predicates", "relation_hint", "claims"],
    }


def parse_statement(
    client: genai.Client, text: str, vocabulary: DomainVocabulary, domain_description: str
) -> StatementParse:
    """v2 extraction: claims plus scope, relevance, mentioned predicates and a relation hint."""
    user_prompt = belief_parser_v2_user_prompt(
        text=text, actions=list(vocabulary.actions), predicates=list(vocabulary.predicates),
        domain_description=domain_description,
    )

    def request() -> Any:
        return client.models.generate_content(
            model=config.MODEL_NAME,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=BELIEF_PARSER_V2_SYSTEM_PROMPT,
                temperature=0.0,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=statement_schema(ALL_RELATIONS),
            ),
        )

    payload = parse_json_response(with_wait_messages(request, doing="analysing a statement"))
    claims = [
        Claim(
            subject=str(c["subject"]).strip().lower(), relation=str(c["relation"]).strip().lower(),
            object=str(c["object"]).strip().lower(), confidence=min(1.0, max(0.0, float(c["confidence"]))),
            is_correction=bool(c.get("is_correction", False)),
        )
        for c in payload.get("claims", []) if c.get("subject") and c.get("relation") and c.get("object")
    ]
    known = {p.lower() for p in vocabulary.predicates}
    return StatementParse(
        claims=claims,
        scope=str(payload.get("scope", "unclear")),
        domain_relevant=bool(payload.get("domain_relevant", False)),
        mentioned_predicates=tuple(p for p in (str(x).strip().lower() for x in payload.get("mentioned_predicates", []))
                                   if p in known),
        relation_hint=str(payload.get("relation_hint", "unknown")),
    )


class GeminiBeliefParser:
    """BeliefParser implementation backed by parse_claims."""

    def __init__(self, client: genai.Client):
        self._client = client

    def parse_statement(self, text: str, vocabulary: DomainVocabulary, domain_description: str) -> StatementParse:
        return parse_statement(self._client, text, vocabulary, domain_description)

    def parse(self, text: str, vocabulary: DomainVocabulary | None = None) -> list[Claim]:
        claims, _ = parse_claims(self._client, text, vocabulary)
        return claims


def claims_to_structured_ingest(
    claims: list[Claim],
    *,
    domain_slug: str,
    source_statement: str,
    belief_type: str = "FACT",
    observed_at: str | None = None,
    session_id: str | None = None,
    revision_strategy: str | None = None,
) -> list[dict[str, Any]]:
    """Maps Claims onto BeliefDB's StructuredIngestBeliefRequest shape. `perspective`
    is deliberately not set here -- beliefdb_client.ingest_structured_beliefs stamps
    it onto every claim for the whole batch. observed_at (ISO-8601) backdates a
    statement made in an earlier session; session_id becomes its conversationId."""
    optional = {
        key: value
        for key, value in (
            ("observedAt", observed_at), ("conversationId", session_id), ("revisionStrategy", revision_strategy),
        )
        if value is not None
    }
    return [
        {
            **optional,
            "correction": claim.is_correction,
            "entityId": domain_slug,
            "entityType": "DOMAIN",
            "subject": claim.subject,
            "relation": claim.relation,
            "value": claim.object,
            "confidence": claim.confidence,
            "beliefType": belief_type,
            "sourceStatement": source_statement,
        }
        for claim in claims
    ]


def alignment_schema(subjects: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "mapping": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string"},
                        "activity": {"type": "string", "enum": [*subjects, "none"]},
                    },
                    "required": ["action", "activity"],
                },
            }
        },
        "required": ["mapping"],
    }


def align_actions(
    client: genai.Client, actions: list[Any], subjects: dict[str, list[str]]
) -> dict[str, str]:
    """Maps each generated-model action onto the human's activity name it implements
    (or none), so AGENT_WORLD beliefs share subjects with HUMAN_MODEL beliefs that were
    stated before this model -- and its action names -- existed. One Gemini call; the
    true model is never involved."""
    if not actions or not subjects:
        return {}

    def request() -> Any:
        return client.models.generate_content(
            model=config.MODEL_NAME,
            contents=action_alignment_user_prompt(actions=actions, subjects=subjects),
            config=types.GenerateContentConfig(
                system_instruction=ACTION_ALIGNMENT_SYSTEM_PROMPT,
                temperature=0.0,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=alignment_schema(sorted(subjects)),
            ),
        )

    payload = parse_json_response(with_wait_messages(request, doing="aligning model actions with your activities"))
    names = {action.name for action in actions}
    return {
        str(item["action"]).lower(): str(item["activity"])
        for item in payload.get("mapping", [])
        if str(item.get("action", "")).lower() in names and item.get("activity") in subjects
    }
