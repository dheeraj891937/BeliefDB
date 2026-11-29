"""Module interfaces for the BeliefDB integration.

Every reasoning component the integration touches is defined here as a
typing.Protocol -- structural typing, no inheritance required -- so a V2
implementation only needs to satisfy the same method signature and be swapped
in at its one construction site in main.py. Nothing else in the pipeline
changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from relation_registry import DomainVocabulary


@dataclass(frozen=True)
class Claim:
    """One atomic fact extracted from free text: subject -> relation -> object."""

    subject: str
    relation: str
    object: str
    confidence: float
    # The text explicitly presents this claim as correcting something said earlier.
    is_correction: bool = False


@dataclass(frozen=True)
class ClarificationOutcome:
    """What happened after one clarification question was asked (or auto-resolved)."""

    act_id: str
    outcome: str
    statement: str | None
    question: str | None = None
    answer: str | None = None
    corrected_relation: str | None = None
    corrected_value: str | None = None
    auto_resolved: bool = False
    kind: str = "divergence"
    question_key: str | None = None
    # The (subject, relation, value) claims this answer asserts, for checking they reached BeliefDB.
    claims: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class ClarificationQuestion:
    """One pending grounding act, rendered for a human in the shared vocabulary."""

    act_id: str
    act_type: str
    utterance: str
    question: str
    options: tuple[str, ...]
    subject: str | None
    agent_relation: str
    agent_value: str
    human_relation: str | None
    human_value: str | None
    # Machine-readable meaning of each numbered option: option i+1 asserts
    # (relation, value) about `subject`; None for "Not sure". Lets a simulated human
    # answer from ground truth without interpreting the prose.
    option_claims: tuple[tuple[str, str] | None, ...] = ()
    # "divergence" (model vs. human), "conflict" (two of the human's own statements),
    # "verify" (is this earlier belief right?) or "vague" (what did this imprecise statement mean?).
    kind: str = "divergence"
    # Multi-select: the answer lists every true option ("1,3"), "0" for none.
    multi: bool = False


@dataclass(frozen=True)
class StatementParse:
    """Everything the v2 extractor reports about one statement."""

    claims: list[Claim]
    scope: str = "this_domain"          # this_domain | other_system | unrelated | unclear
    domain_relevant: bool = True        # says something about how the domain works (even if vague)
    mentioned_predicates: tuple[str, ...] = ()
    relation_hint: str = "unknown"      # forbids | requires | unknown (for vague statements)


class BeliefParser(Protocol):
    """Free text -> structured claims. Extraction only -- never decides relation
    semantics (exclusivity/pairing); that is BeliefDB's job."""

    def parse(self, text: str, vocabulary: "DomainVocabulary | None" = None) -> list[Claim]:
        ...


class ClarificationResponder(Protocol):
    """Whoever answers clarification questions: the terminal user, or a simulated
    human in experiments. Returns raw answer text ("1"/"2"/"3", free text, or ""
    to skip); interpreting it is the ClarificationGenerator's job."""

    def answer(self, question: ClarificationQuestion) -> str:
        ...


class ClarificationGenerator(Protocol):
    """Open divergences -> a bounded number of clarification questions, with every
    answer recorded back into BeliefDB as a structured outcome."""

    def generate(self, entity_id: str, divergences: list[dict[str, Any]]) -> list[ClarificationOutcome]:
        ...


class GroundingProvider(Protocol):
    """Belief state -> the grounded context handed to the PDDL generation prompt."""

    def get_context(self, entity_id: str) -> dict[str, Any]:
        ...
