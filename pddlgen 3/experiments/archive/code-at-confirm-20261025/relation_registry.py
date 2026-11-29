"""Shared relation vocabulary between the HUMAN_MODEL and the AGENT_WORLD.

BeliefDB only detects a divergence when two beliefs share a subject and their
relations are declared exclusive or paired. Free-form claim extraction never
satisfies that (each side invents its own relation names), so this module fixes
one vocabulary for PDDL domain modelling:

    subject  = an action name of the current best model   (e.g. "pick-up")
    relation = one of RELATION_PAIRS below                 (e.g. "requires")
    value    = a predicate name                            (e.g. "clear")

Each positive relation is declared paired with its negation, so
"pick-up requires clear" vs "pick-up does_not_require clear" is a contradiction.

The AGENT_WORLD side is derived deterministically from the selected model's PDDL
(no LLM, no prose parsing) under a closed-world reading: every (action, predicate)
pair gets exactly one of requires/does_not_require, forbids/does_not_forbid,
adds/does_not_add and deletes/does_not_delete. The HUMAN_MODEL side is extracted
by belief_parser against the DomainVocabulary built here.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Callable

from interfaces import Claim
from pddl_validation import _parse_sexpr, remove_comments, strip_markdown_fence


RELATION_PAIRS: dict[str, str] = {
    "requires": "does_not_require",
    "forbids": "does_not_forbid",
    "adds": "does_not_add",
    "deletes": "does_not_delete",
}
NEGATED_RELATIONS: dict[str, str] = {negative: positive for positive, negative in RELATION_PAIRS.items()}
ALL_RELATIONS: tuple[str, ...] = tuple(RELATION_PAIRS) + tuple(NEGATED_RELATIONS)

_RELATION_PHRASES: dict[str, str] = {
    "requires": "requires '{v}' to be true beforehand",
    "does_not_require": "does not require '{v}' to be true",
    "forbids": "requires '{v}' to be false beforehand",
    "does_not_forbid": "does not require '{v}' to be false",
    "adds": "makes '{v}' true",
    "does_not_add": "does not make '{v}' true",
    "deletes": "makes '{v}' false",
    "does_not_delete": "does not make '{v}' false",
}


def paired_relation(relation: str) -> str | None:
    """The declared negation of a vocabulary relation, or None for any other relation."""
    return RELATION_PAIRS.get(relation) or NEGATED_RELATIONS.get(relation)


def describe(relation: str, value: str) -> str:
    """Plain-language phrase for one vocabulary belief, used in clarification questions."""
    template = _RELATION_PHRASES.get(relation)
    return template.format(v=value) if template else f"{relation} '{value}'"


@dataclass(frozen=True)
class ActionSchema:
    """The literal content of one PDDL action, reduced to predicate names."""

    name: str
    requires: frozenset[str]
    forbids: frozenset[str]
    adds: frozenset[str]
    deletes: frozenset[str]


@dataclass(frozen=True)
class DomainVocabulary:
    """Action and predicate names both perspectives must use as subjects/values."""

    actions: tuple[str, ...]
    predicates: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return not self.actions

    def signature(self) -> str:
        """Changes whenever the action or predicate names change -- the trigger for
        re-extracting the human's statements against the new vocabulary."""
        joined = "|".join(sorted(self.actions)) + "#" + "|".join(sorted(self.predicates))
        return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> dict[str, list[str]]:
        return {"actions": list(self.actions), "predicates": list(self.predicates)}

    @classmethod
    def from_dict(cls, data: object) -> "DomainVocabulary | None":
        if not isinstance(data, dict):
            return None
        actions = data.get("actions") or []
        predicates = data.get("predicates") or []
        if not isinstance(actions, list) or not isinstance(predicates, list):
            return None
        return cls(actions=tuple(str(a) for a in actions), predicates=tuple(str(p) for p in predicates))


def _domain_tree(domain_text: str) -> list:
    return _parse_sexpr(remove_comments(strip_markdown_fence(domain_text)).strip())


def _sections(node: list, keyword: str) -> list[list]:
    return [
        child for child in node
        if isinstance(child, list) and child and isinstance(child[0], str) and child[0].lower() == keyword
    ]


def _keyword_value(action: list, keyword: str) -> object:
    for index, token in enumerate(action[:-1]):
        if isinstance(token, str) and token.lower() == keyword:
            return action[index + 1]
    return None


def _literals(node: object) -> list[tuple[bool, str]]:
    """Flatten an (and ...) of atoms / (not atom) into (positive, predicate) pairs.
    Only :strips and :negative-preconditions are allowed in generated domains, so
    and/not are the only connectives that can appear; anything else is skipped."""
    if not isinstance(node, list) or not node:
        return []
    head = node[0]
    if not isinstance(head, str):
        return []
    lowered = head.lower()
    if lowered == "and":
        return [literal for child in node[1:] for literal in _literals(child)]
    if lowered == "not":
        inner = node[1] if len(node) > 1 else None
        if isinstance(inner, list) and inner and isinstance(inner[0], str) and inner[0] != "=":
            return [(False, inner[0].lower())]
        return []
    if lowered in {"or", "imply", "forall", "exists", "when", "="}:
        return []
    return [(True, lowered)]


def parse_predicates(domain_text: str) -> list[str]:
    tree = _domain_tree(domain_text)
    names: list[str] = []
    for section in _sections(tree, ":predicates"):
        for atom in section[1:]:
            if isinstance(atom, list) and atom and isinstance(atom[0], str):
                name = atom[0].lower()
                if name not in names:
                    names.append(name)
    return names


def parse_actions(domain_text: str) -> list[ActionSchema]:
    tree = _domain_tree(domain_text)
    actions: list[ActionSchema] = []
    for action in _sections(tree, ":action"):
        if len(action) < 2 or not isinstance(action[1], str):
            continue
        precondition = _literals(_keyword_value(action, ":precondition"))
        effect = _literals(_keyword_value(action, ":effect"))
        actions.append(ActionSchema(
            name=action[1].lower(),
            requires=frozenset(name for positive, name in precondition if positive),
            forbids=frozenset(name for positive, name in precondition if not positive),
            adds=frozenset(name for positive, name in effect if positive),
            deletes=frozenset(name for positive, name in effect if not positive),
        ))
    return actions


def vocabulary_from_domain(domain_text: str) -> DomainVocabulary:
    actions = parse_actions(domain_text)
    predicates = parse_predicates(domain_text)
    # Predicates used in actions but missing from :predicates still belong to the vocabulary.
    for action in actions:
        for name in sorted(action.requires | action.forbids | action.adds | action.deletes):
            if name not in predicates:
                predicates.append(name)
    return DomainVocabulary(actions=tuple(a.name for a in actions), predicates=tuple(predicates))


def agent_world_claims(
    domain_text: str, *, confidence: float, alignment: dict[str, str] | None = None
) -> list[Claim]:
    """Closed-world AGENT_WORLD claims for one PDDL model: for every subject and every
    predicate, exactly one side of each relation pair.

    The subject is the action name, or -- when `alignment` maps model actions onto the
    human's own activity names -- that activity. An activity covered by several model
    actions (e.g. "pick up" = pick-up-from-table + pick-up-from-block) holds a relation
    when every one of its actions does, its negation when none does, and nothing when
    the actions differ: a mixed group means the model implements a conditional rule
    ("only heavy pick-ups require a heavy-capable crane"), which a flat claim about the
    whole activity can neither confirm nor contradict."""
    vocabulary = vocabulary_from_domain(domain_text)
    groups: dict[str, list[ActionSchema]] = {}
    for action in parse_actions(domain_text):
        subject = (alignment or {}).get(action.name) or action.name
        groups.setdefault(subject, []).append(action)
    claims: list[Claim] = []
    for subject, actions in groups.items():
        for predicate in vocabulary.predicates:
            for positive, negative in RELATION_PAIRS.items():
                held = {predicate in getattr(action, positive) for action in actions}
                if len(held) > 1:
                    continue  # conditional within the activity: no flat claim
                claims.append(Claim(
                    subject=subject, relation=positive if held.pop() else negative, object=predicate,
                    confidence=confidence,
                ))
    return claims


def declare_relations(declare: Callable[..., object]) -> None:
    """Declares every vocabulary relation as non-exclusive and paired with its
    negation. Idempotent on the BeliefDB side (PUT upsert)."""
    for positive, negative in RELATION_PAIRS.items():
        declare(positive, exclusive=False, paired_relation=negative)
        declare(negative, exclusive=False, paired_relation=positive)
