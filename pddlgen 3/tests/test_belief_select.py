from __future__ import annotations

import belief_v2
from accuracy import select_parents


def cand(matches, consistency=None):
    d = {"match_count": len(matches), "matched_testcases": list(matches)}
    if consistency is not None:
        d["belief_consistency"] = consistency
    return d


ALL = ["a", "b", "c"]


def test_without_scores_the_original_label_tie_break_is_kept():
    # v1 behaviour: equally scoring preserved parents (P*) outrank new candidates (C*).
    per = {"C1": cand(ALL), "C2": cand(ALL), "P1": cand(ALL), "P2": cand(ALL)}
    assert select_parents(per)["chosen"] == ["P2", "P1"]
    zeros = {k: {**v, "belief_consistency": 0.0} for k, v in per.items()}
    assert select_parents(zeros)["chosen"] == ["P2", "P1"]


def test_consistency_breaks_ties_but_never_overrides_accuracy():
    per = {"C1": cand(ALL, 2.0), "C2": cand(ALL, 1.0), "P1": cand(ALL, 0.0), "P2": cand(["a", "b"], 5.0)}
    first, second = select_parents(per)["chosen"]
    assert first == "C1"            # tie on 3 matches, best agreement with the user's beliefs
    assert second == "C2"           # no candidate adds coverage; then match count; then consistency


def test_consistency_is_confidence_weighted_agreement_minus_contradiction():
    beliefs = [
        {"subject": "pick-up", "relation": "forbids", "value": "flagged", "confidence": 0.98},
        {"subject": "stack", "relation": "forbids", "value": "marked", "confidence": 0.9},
        {"subject": "stack", "relation": "weird", "value": "x", "confidence": 1.0},   # unpaired: ignored
        {"subject": "drop", "relation": "requires", "value": "clear", "confidence": 0.5},  # model silent
    ]
    held = {("pick-up", "forbids", "flagged"), ("stack", "does_not_forbid", "marked")}
    assert belief_v2.consistency(beliefs, held) == round(0.98 - 0.9, 4)
    assert belief_v2.consistency([], held) == 0.0
