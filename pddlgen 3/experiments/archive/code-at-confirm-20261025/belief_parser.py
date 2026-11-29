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
from interfaces import Claim
from prompt import (
    BELIEF_PARSER_SYSTEM_PROMPT,
    BELIEF_PARSER_VOCAB_SYSTEM_PROMPT,
    belief_parser_user_prompt,
    belief_parser_vocab_user_prompt,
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


class GeminiBeliefParser:
    """BeliefParser implementation backed by parse_claims."""

    def __init__(self, client: genai.Client):
        self._client = client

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
