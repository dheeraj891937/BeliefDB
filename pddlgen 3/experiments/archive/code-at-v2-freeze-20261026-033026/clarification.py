"""Clarification Generator: turns BeliefDB's pending grounding acts into questions
and records every answer back as a structured outcome.

Implements the ClarificationGenerator Protocol from interfaces.py. Compared to the
first version (first ASK act only, every answer stored as raw HUMAN_CORRECTED text):

* every interrupting act type is handled -- ASK, TELL and CONFIRM. With the default
  BeliefDB costs the policy almost always picks TELL for a HYPOTHETICAL agent belief,
  so an ASK-only client would never ask anything. Each act is put to the human as a
  question about the divergence it belongs to.
* up to config.BELIEFDB_MAX_QUESTIONS_PER_ROUND questions per round; acts that are not
  asked (or skipped) stay PLANNED and are asked in a later round, so no divergence is
  stranded behind a never-answered act.
* answers map onto all outcomes: "1" model right -> HUMAN_CONFIRMED, "2" model wrong
  -> HUMAN_CORRECTED with the structured negation, "3" -> HUMAN_UNSURE, and free text
  is parsed with the shared vocabulary into a structured correction.
* a divergence whose human side was already settled in an earlier clarification is
  re-applied automatically instead of asking the human the same question again.

Who answers is a ClarificationResponder: the terminal by default, a simulated human in
experiment.py.
"""

from __future__ import annotations

from typing import Any, Callable

import re

import beliefdb_client
import belief_v2
import config
from interfaces import BeliefParser, Claim, ClarificationOutcome, ClarificationQuestion, ClarificationResponder
from io_utils import read_multiline
from relation_registry import DomainVocabulary, describe, paired_relation

_CONFIRM_WORDS = {"1", "model", "yes", "y", "right", "correct", "the model is right"}
_REJECT_WORDS = {"2", "no", "n", "wrong", "incorrect", "the model is wrong"}
_UNSURE_WORDS = {"3", "unsure", "not sure", "dont know", "don't know", "idk", "?"}


class TerminalResponder:
    """ClarificationResponder that asks the person at the terminal."""

    def answer(self, question: ClarificationQuestion) -> str:
        print(f"\n[BeliefDB {question.act_type}] {question.utterance}")
        print(question.question)
        for option in question.options:
            print(f"  {option}")
        return read_multiline(
            "Your answer (a number, or a correction in your own words; leave blank to skip):",
            required=False,
        )


def _subject_phrase(subject: str | None) -> str:
    return f"action '{subject}' " if subject else ""


def correction_for_rejection(divergence: dict[str, Any]) -> tuple[str, str] | None:
    """The structured belief meaning "the agent's belief is wrong": the paired
    negation of the agent's relation for vocabulary relations, otherwise the human's
    own value under the agent's relation (exclusive relations)."""
    agent_relation = divergence.get("agentRelation") or divergence.get("relation")
    negation = paired_relation(agent_relation)
    if negation:
        return negation, divergence["agentValue"]
    if divergence.get("humanValue"):
        return agent_relation, divergence["humanValue"]
    return None


def build_question(act: dict[str, Any], divergence: dict[str, Any]) -> ClarificationQuestion:
    subject = divergence.get("agentSubject")
    agent_relation = divergence.get("agentRelation") or divergence.get("relation")
    agent_value = divergence["agentValue"]
    human_relation = divergence.get("humanRelation")
    human_value = divergence.get("humanValue")
    who = _subject_phrase(subject)
    if human_relation and human_value is not None:
        text = (
            f"For {who}the current model {describe(agent_relation, agent_value)}, but from what "
            f"you said it {describe(human_relation, human_value)}. Which is correct?"
        )
    else:
        text = f"For {who}the current model {describe(agent_relation, agent_value)}. Is that right?"
    options = [f"1) The model is right: {who}{describe(agent_relation, agent_value)}"]
    option_claims: list[tuple[str, str] | None] = [(agent_relation, agent_value)]
    rejection = correction_for_rejection(divergence)
    if rejection:
        options.append(f"2) The model is wrong: {who}{describe(*rejection)}")
        option_claims.append(rejection)
    options.append(f"{len(options) + 1}) Not sure")
    option_claims.append(None)
    return ClarificationQuestion(
        act_id=act["id"],
        act_type=act.get("actType", "ASK"),
        utterance=act.get("utterance", ""),
        question=text,
        options=tuple(options),
        subject=subject,
        agent_relation=agent_relation,
        agent_value=agent_value,
        human_relation=human_relation,
        human_value=human_value,
        option_claims=tuple(option_claims),
        kind="divergence",
    )


def _day(timestamp: str | None) -> str:
    return (timestamp or "")[:10] or "an earlier session"


def build_conflict_question(conflict: dict[str, Any]) -> ClarificationQuestion:
    """Two of the human's own statements contradict and no explicit correction settled
    it (BeliefDB kept both as an open conflict). Option 1 = earlier, 2 = later."""
    earlier, later = conflict["earlier"], conflict["later"]
    subject = earlier.get("subject")
    who = _subject_phrase(subject)
    text = (
        f"You told me different things about {who.strip() or 'this'} on different days. "
        f"On {_day(earlier.get('validFrom'))} you said: \"{earlier.get('sourceStatement', '').strip()}\" "
        f"On {_day(later.get('validFrom'))} you said: \"{later.get('sourceStatement', '').strip()}\" "
        "Which one holds now?"
    )
    return ClarificationQuestion(
        act_id=conflict["id"],
        act_type="CONFLICT",
        utterance=conflict.get("reason") or "",
        question=text,
        options=(
            f"1) The earlier statement: {who}{describe(earlier['relation'], earlier['value'])}",
            f"2) The later statement: {who}{describe(later['relation'], later['value'])}",
            "3) Not sure",
        ),
        subject=subject,
        agent_relation=earlier["relation"],
        agent_value=earlier["value"],
        human_relation=later["relation"],
        human_value=later["value"],
        option_claims=((earlier["relation"], earlier["value"]), (later["relation"], later["value"]), None),
        kind="conflict",
    )


def question_key(question: ClarificationQuestion) -> str:
    """Identity of what is being asked, stable across rounds (acts are re-planned with
    new ids, so the act id cannot be used to count repeated attempts)."""
    return f"{question.kind}|{question.subject}|{question.agent_relation}|{question.agent_value}"


def match_correction(claims: list[Claim], divergence: dict[str, Any]) -> tuple[str, str | None, str | None]:
    """Reads a free-text answer's parsed claims against one divergence. Returns
    (outcome, corrected_relation, corrected_value); outcome is HUMAN_UNSURE when no
    claim addresses the divergence's subject and property."""
    subject = (divergence.get("agentSubject") or "").strip().lower()
    agent_relation = divergence.get("agentRelation") or divergence.get("relation")
    agent_value = (divergence.get("agentValue") or "").strip().lower()
    negation = paired_relation(agent_relation)
    if subject:
        relevant = [claim for claim in claims if claim.subject == subject]
        for claim in relevant:
            if claim.object == agent_value and claim.relation == agent_relation:
                return "HUMAN_CONFIRMED", None, None
            if claim.object == agent_value and negation and claim.relation == negation:
                return "HUMAN_CORRECTED", claim.relation, claim.object
        if negation is None:
            for claim in relevant:
                if claim.relation == agent_relation and claim.object != agent_value:
                    return "HUMAN_CORRECTED", claim.relation, claim.object
    return "HUMAN_UNSURE", None, None


class GroundingDialogue:
    """ClarificationGenerator over all pending interrupting acts of one entity."""

    def __init__(
        self,
        *,
        parser: BeliefParser,
        vocabulary: DomainVocabulary | None,
        responder: ClarificationResponder,
        max_questions: int,
        ingest_human_claims: Callable[[list[Claim], str], None] | None = None,
        attempts: dict[str, int] | None = None,
        max_attempts: int = 2,
        effects: "belief_v2.Effects | None" = None,
    ):
        self._effects = effects
        self._parser = parser
        self._vocabulary = vocabulary
        self._responder = responder
        self._max_questions = max_questions
        self._ingest_human_claims = ingest_human_claims
        # Persisted by the caller across rounds: question key -> attempts without a
        # usable answer (blank or "not sure"). At max_attempts the question is closed
        # and never asked again, so an unanswerable question cannot loop forever.
        self._attempts = attempts if attempts is not None else {}
        self._max_attempts = max_attempts
        # Every question put to the human this call, answered or not (for metrics/logs).
        self.asked: list[dict[str, Any]] = []

    def generate(
        self,
        entity_id: str,
        divergences: list[dict[str, Any]],
        conflicts: list[dict[str, Any]] | None = None,
        vague_items: list[dict[str, Any]] | None = None,
        verify_items: list[dict[str, Any]] | None = None,
    ) -> list[ClarificationOutcome]:
        """Priority within the per-round budget: contradictions among the user's own statements,
        vague statements, model-vs-user divergences, then verification of unverified beliefs."""
        outcomes: list[ClarificationOutcome] = []
        budget = [self._max_questions]
        for conflict in conflicts or []:
            outcome = self._ask_conflict(conflict, budget)
            if outcome is not None:
                outcomes.append(outcome)
        for item in vague_items or []:
            outcome = self._ask_vague(item, budget)
            if outcome is not None:
                outcomes.append(outcome)
        if divergences:
            outcomes.extend(self._ask_divergences(entity_id, divergences, budget))
        for item in verify_items or []:
            outcome = self._ask_verify(item, budget)
            if outcome is not None:
                outcomes.append(outcome)
        return outcomes

    def _ask_divergences(self, entity_id: str, divergences: list[dict[str, Any]], budget: list[int]) -> list[ClarificationOutcome]:
        outcomes: list[ClarificationOutcome] = []
        by_id = {divergence["id"]: divergence for divergence in divergences}
        beliefdb_client.plan(entity_id)
        pending = [
            act for act in beliefdb_client.list_acts(entity_id)
            if act.get("status") == "PLANNED"
            and act.get("actType") != "SILENT"
            and act.get("divergenceId") in by_id
        ]
        pending.sort(key=lambda act: -float(act.get("netUtility") or 0.0))

        for act in pending:
            divergence = by_id[act["divergenceId"]]
            if divergence.get("humanGroundedAt") and divergence.get("humanRelation"):
                outcomes.append(self._reapply_settled(act, divergence))
                continue
            question = build_question(act, divergence)
            raw = self._put(question, budget)
            if raw is None:
                continue
            if not raw or self._is_unsure(raw):
                outcome = self._unanswered(act["id"], question, raw, record=lambda o, s: beliefdb_client.record_outcome(
                    act["id"], o, s))
                if outcome is not None:
                    outcomes.append(outcome)
                continue
            outcome = self._interpret(act, divergence, question, raw)
            if outcome.outcome == "HUMAN_UNSURE":
                key = question_key(question)
                self._attempts[key] = self._attempts.get(key, 0) + 1
            outcomes.append(outcome)
        return outcomes

    def _ask_verify(self, item: dict[str, Any], budget: list[int]) -> ClarificationOutcome | None:
        question = belief_v2.build_verify_question(item)
        if question is None or self._effects is None:
            return None
        raw = self._put(question, budget)
        if raw is None:
            return None
        key = question_key(question)
        norm = raw.lower().strip().strip(".!")
        if norm in {"1", "yes", "y", "right", "correct"}:
            claims, outcome = self._effects.confirm(item), "BELIEF_CONFIRMED"
        elif norm in {"2", "no", "n", "wrong", "incorrect"}:
            claims, outcome = self._effects.refute(item), "BELIEF_REFUTED"
        else:
            return self._unanswered(item["belief_id"], question, raw, record=lambda o, s: None)
        return ClarificationOutcome(act_id=item["belief_id"], outcome=outcome, statement=raw, question=question.question,
                                    answer=raw, kind="verify", question_key=key, claims=claims)

    def _ask_vague(self, item: dict[str, Any], budget: list[int]) -> ClarificationOutcome | None:
        if self._effects is None:
            return None
        question = belief_v2.build_vague_question(item)
        raw = self._put(question, budget)
        if raw is None:
            return None
        key = question_key(question)
        digits = [int(x) for x in re.findall(r"\d+", raw)]
        if not digits or any(d > len(item["subjects"]) for d in digits):
            return self._unanswered(item["entry_id"], question, raw, record=lambda o, s: None)
        chosen = [question.option_claims[d - 1] for d in sorted(set(digits)) if d >= 1]
        claims = self._effects.apply_vague(item, chosen)
        return ClarificationOutcome(act_id=item["entry_id"], outcome="VAGUE_CLARIFIED" if claims else "VAGUE_NONE",
                                    statement=raw, question=question.question, answer=raw, kind="vague",
                                    question_key=key, claims=claims)

    def _put(self, question: ClarificationQuestion, budget: list[int]) -> str | None:
        """Asks the question unless it was closed after repeated non-answers or the
        per-round budget is spent (None = not asked)."""
        key = question_key(question)
        if self._attempts.get(key, 0) >= self._max_attempts or budget[0] <= 0:
            return None
        budget[0] -= 1
        raw = (self._responder.answer(question) or "").strip()
        self.asked.append({
            "key": key, "kind": question.kind, "act_type": question.act_type,
            "question": question.question, "options": list(question.options), "answer": raw,
        })
        return raw

    @staticmethod
    def _is_unsure(raw: str) -> bool:
        return raw.lower().strip().strip(".!") in _UNSURE_WORDS

    def _unanswered(
        self, ref_id: str, question: ClarificationQuestion, raw: str, *, record: Callable[[str, str | None], object]
    ) -> ClarificationOutcome | None:
        """Blank or "not sure": counted; the final allowed attempt closes the question
        in BeliefDB (NO_RESPONSE / HUMAN_UNSURE) so it is not re-asked every round."""
        key = question_key(question)
        self._attempts[key] = self._attempts.get(key, 0) + 1
        final = self._attempts[key] >= self._max_attempts
        outcome = "HUMAN_UNSURE" if raw else "NO_RESPONSE"
        if not final and not raw:
            return None  # leave pending; asked again next round
        record(outcome, raw or None)
        if final:
            print(f"[BeliefDB] No usable answer after {self._attempts[key]} attempts; not asking again: {key}")
        return ClarificationOutcome(
            act_id=ref_id, outcome=outcome, statement=raw or None, question=question.question, answer=raw,
            kind=question.kind, question_key=key,
        )

    def _ask_conflict(self, conflict: dict[str, Any], budget: list[int]) -> ClarificationOutcome | None:
        question = build_conflict_question(conflict)
        raw = self._put(question, budget)
        if raw is None:
            return None
        if not raw or self._is_unsure(raw):
            # An open conflict has no outcome endpoint: leaving it open IS "unsure".
            return self._unanswered(conflict["id"], question, raw, record=lambda o, s: None)
        normalized = raw.lower().strip().strip(".!")
        winner = None
        if normalized in {"1", "earlier", "the earlier statement"}:
            winner = conflict["earlier"]
        elif normalized in {"2", "later", "the later statement"}:
            winner = conflict["later"]
        else:
            try:
                claims = self._parser.parse(raw, self._vocabulary)
            except Exception as exc:  # a failed extraction call must not abort the round
                print(f"Could not interpret the answer ({exc}); leaving the conflict open.")
                claims = []
            for side in (conflict["earlier"], conflict["later"]):
                if any(c.subject == (side.get("subject") or "") and c.relation == side["relation"]
                       and c.object == side["value"] for c in claims):
                    winner = side
                    break
        if winner is None:
            return self._unanswered(conflict["id"], question, raw or "unsure", record=lambda o, s: None)
        beliefdb_client.resolve_conflict(conflict["id"], winner["id"], f"Human clarified: {raw}")
        return ClarificationOutcome(
            act_id=conflict["id"], outcome="CONFLICT_RESOLVED", statement=raw, question=question.question,
            answer=raw, corrected_relation=winner["relation"], corrected_value=winner["value"],
            kind="conflict", question_key=question_key(question),
        )

    def _reapply_settled(self, act: dict[str, Any], divergence: dict[str, Any]) -> ClarificationOutcome:
        """The human already settled this (their belief is grounded) and a newer model
        regressed: re-apply their answer without interrupting them again."""
        relation, value = divergence["humanRelation"], divergence["humanValue"]
        statement = f"Previously settled with the user: {_subject_phrase(divergence.get('agentSubject'))}{describe(relation, value)}"
        print(f"\n[BeliefDB] {statement} -- the new model contradicted it, re-applied automatically.")
        return self._record(
            act, "HUMAN_CORRECTED", statement,
            question=None, answer=None, relation=relation, value=value, auto_resolved=True,
            key=f"divergence|{divergence.get('agentSubject')}|{divergence.get('agentRelation')}|"
                f"{divergence.get('agentValue')}",
        )

    def _interpret(
        self, act: dict[str, Any], divergence: dict[str, Any], question: ClarificationQuestion, raw: str
    ) -> ClarificationOutcome:
        normalized = raw.lower().strip().strip(".!")
        if normalized in _CONFIRM_WORDS:
            return self._record(act, "HUMAN_CONFIRMED", raw, question=question.question, answer=raw, key=question_key(question))
        if normalized in _UNSURE_WORDS:
            return self._record(act, "HUMAN_UNSURE", raw, question=question.question, answer=raw, key=question_key(question))
        if normalized in _REJECT_WORDS:
            rejection = correction_for_rejection(divergence)
            if rejection is None:
                return self._record(act, "HUMAN_UNSURE", raw, question=question.question, answer=raw, key=question_key(question))
            relation, value = rejection
            statement = f"User: {_subject_phrase(question.subject)}{describe(relation, value)}"
            return self._record(
                act, "HUMAN_CORRECTED", statement,
                question=question.question, answer=raw, key=question_key(question), relation=relation, value=value,
            )

        try:
            claims = self._parser.parse(raw, self._vocabulary)
        except Exception as exc:  # a failed extraction call must not abort the round
            print(f"Could not interpret the answer ({exc}); recording it as unsure.")
            claims = []
        outcome, relation, value = match_correction(claims, divergence)
        if outcome == "HUMAN_UNSURE" and claims and self._ingest_human_claims is not None:
            # The answer said something, just not about this divergence -- keep it as
            # ordinary HUMAN_MODEL facts rather than dropping it.
            self._ingest_human_claims(claims, raw)
        return self._record(
            act, outcome, raw, question=question.question, answer=raw, key=question_key(question), relation=relation, value=value,
        )

    @staticmethod
    def _record(
        act: dict[str, Any],
        outcome: str,
        statement: str | None,
        *,
        question: str | None,
        answer: str | None,
        relation: str | None = None,
        value: str | None = None,
        auto_resolved: bool = False,
        key: str | None = None,
    ) -> ClarificationOutcome:
        beliefdb_client.record_outcome(
            act["id"], outcome, statement, corrected_relation=relation, corrected_value=value,
            supersede=config.BELIEFDB_V2_REVISION,
        )
        return ClarificationOutcome(
            act_id=act["id"],
            outcome=outcome,
            statement=statement,
            question=question,
            answer=answer,
            corrected_relation=relation,
            corrected_value=value,
            auto_resolved=auto_resolved,
            kind="divergence",
            question_key=key,
        )
