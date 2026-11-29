"""Deterministic simulated human for experiments: answers clarification questions
from the ground-truth PDDL, with no LLM call.

The true model is read only here (and by the evaluator); it never reaches Gemini or
the candidate generator. A question is about a subject (an action of the generated
model, or the human's own name for an activity) and offers numbered options that
each assert one (relation, predicate) claim -- see ClarificationQuestion.option_claims.
The oracle

1. finds the true-model actions the subject stands for: each generated-model action
   behind the subject is matched to the most similar true action(s) by effects and
   name; with no generated action, by name alone;
2. reads the claim's truth value from those true actions (relation_registry
   semantics: requires/forbids = positive/negative precondition, adds/deletes =
   add/delete effect, does_not_* = the negation);
3. answers the number of the true option, or "3" (not sure) when the matched true
   actions disagree -- e.g. a generic "pick-up" covering both the table and the
   block case, where only the table case frees table space.
"""

from __future__ import annotations

import random
from difflib import SequenceMatcher
from typing import Callable

from interfaces import ClarificationQuestion
from relation_registry import NEGATED_RELATIONS, ActionSchema, parse_actions

UNSURE = "3"


def _effects(action: ActionSchema) -> set[tuple[str, str]]:
    return {("adds", p) for p in action.adds} | {("deletes", p) for p in action.deletes}


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def _name_similarity(a: str, b: str) -> float:
    strip = lambda name: name.replace("-", "").replace("_", "").lower()  # noqa: E731
    return SequenceMatcher(None, strip(a), strip(b)).ratio()


class GroundTruthOracle:
    def __init__(
        self,
        true_domain_text: str,
        model_context: Callable[[], tuple[str | None, dict[str, str]]] = lambda: (None, {}),
        *,
        noise: float = 0.0,
        seed: int = 0,
    ):
        """model_context returns (selected generated-model PDDL or None, alignment of
        generated action name -> human subject) at question time. With noise > 0 the
        simulated human is unreliable: each determinate answer is, with that
        probability, replaced by a wrong option (or "not sure" when there is none)."""
        self._true = {action.name: action for action in parse_actions(true_domain_text)}
        self._model_context = model_context
        self._noise = noise
        self._rng = random.Random(seed)
        self.log: list[dict[str, object]] = []

    def true_actions_for(self, subject: str | None) -> list[str]:
        if not subject:
            return []
        domain_text, alignment = self._model_context()
        model_actions = parse_actions(domain_text) if domain_text else []
        behind = [a for a in model_actions if alignment.get(a.name, a.name) == subject]
        matched: set[str] = set()
        for action in behind:
            scores = {
                name: _jaccard(_effects(action), _effects(true)) + 0.5 * _name_similarity(action.name, name)
                for name, true in self._true.items()
            }
            best = max(scores.values())
            matched |= {name for name, score in scores.items() if score >= best - 1e-9}
        if matched:
            return sorted(matched)
        scores = {name: _name_similarity(subject, name) for name in self._true}
        best = max(scores.values(), default=0.0)
        return sorted(name for name, score in scores.items() if best > 0.5 and score >= best - 0.05)

    def truth(self, subject: str | None, relation: str, value: str) -> bool | None:
        """True/False when every true action behind the subject agrees, else None."""
        names = self.true_actions_for(subject)
        positive = NEGATED_RELATIONS.get(relation, relation)
        if not names or positive not in ("requires", "forbids", "adds", "deletes"):
            return None
        held = {value in getattr(self._true[name], positive) for name in names}
        if len(held) != 1:
            return None
        value_held = held.pop()
        return (not value_held) if relation in NEGATED_RELATIONS else value_held

    def answer(self, question: ClarificationQuestion) -> str:
        if question.multi:
            # Every option carries its own (subject, relation, value) triple; select all true ones,
            # "0" when none is. The noisy-user setting does not apply to multi-select questions.
            chosen = [str(i) for i, claim in enumerate(question.option_claims, start=1)
                      if claim is not None and len(claim) == 3 and self.truth(claim[0], claim[1], claim[2]) is True]
            given = ",".join(chosen) if chosen else "0"
            self.log.append({"question_key": f"{question.kind}|{question.subject}|{question.agent_relation}|"
                                             f"{question.agent_value}", "truthful": given, "given": given})
            return given
        truthful = UNSURE
        for index, claim in enumerate(question.option_claims, start=1):
            if claim is not None and self.truth(question.subject, *claim) is True:
                truthful = str(index)
                break
        given = truthful
        if truthful != UNSURE and self._noise > 0 and self._rng.random() < self._noise:
            wrong = [str(i) for i, c in enumerate(question.option_claims, start=1) if c is not None and str(i) != truthful]
            given = wrong[0] if wrong else UNSURE
        self.log.append({"question_key": f"{question.kind}|{question.subject}|{question.agent_relation}|"
                                         f"{question.agent_value}", "truthful": truthful, "given": given})
        return given
