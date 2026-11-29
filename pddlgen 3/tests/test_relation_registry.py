from __future__ import annotations

from conftest import SAMPLE_DOMAIN

from relation_registry import (
    ALL_RELATIONS,
    RELATION_PAIRS,
    agent_world_claims,
    declare_relations,
    describe,
    paired_relation,
    parse_actions,
    vocabulary_from_domain,
)


def test_parse_actions_reads_preconditions_and_effects():
    actions = {action.name: action for action in parse_actions(SAMPLE_DOMAIN)}
    assert set(actions) == {"pick-up", "put-down"}
    pick_up = actions["pick-up"]
    assert pick_up.requires == {"handempty", "on"}
    assert pick_up.forbids == {"heavy"}
    assert pick_up.adds == {"clear", "holding"}
    assert pick_up.deletes == {"on", "handempty"}


def test_vocabulary_lists_actions_and_predicates():
    vocabulary = vocabulary_from_domain(SAMPLE_DOMAIN)
    assert vocabulary.actions == ("pick-up", "put-down")
    assert vocabulary.predicates == ("clear", "handempty", "heavy", "on", "holding")


def test_vocabulary_signature_tracks_names_only():
    renamed = SAMPLE_DOMAIN.replace("pick-up", "lift")
    assert vocabulary_from_domain(SAMPLE_DOMAIN).signature() == vocabulary_from_domain(SAMPLE_DOMAIN).signature()
    assert vocabulary_from_domain(SAMPLE_DOMAIN).signature() != vocabulary_from_domain(renamed).signature()


def test_agent_claims_are_closed_world():
    claims = agent_world_claims(SAMPLE_DOMAIN, confidence=0.9)
    # 2 actions x 5 predicates x 4 relation pairs, exactly one side of each pair.
    assert len(claims) == 2 * 5 * 4
    by_key = {(c.subject, c.object, c.relation) for c in claims}
    assert ("pick-up", "on", "requires") in by_key
    assert ("pick-up", "clear", "does_not_require") in by_key
    assert ("pick-up", "heavy", "forbids") in by_key
    assert ("put-down", "on", "adds") in by_key
    assert ("put-down", "clear", "deletes") in by_key
    assert all(c.confidence == 0.9 for c in claims)
    for subject in ("pick-up", "put-down"):
        for predicate in ("clear", "handempty", "heavy", "on", "holding"):
            for positive, negative in RELATION_PAIRS.items():
                sides = [k for k in by_key if k[0] == subject and k[1] == predicate and k[2] in (positive, negative)]
                assert len(sides) == 1


def test_missing_precondition_contradicts_human_claim_under_pairing():
    """A human saying "pick-up requires clear" must contradict this model under
    BeliefDB's rule: same subject, paired relations, same value."""
    claims = agent_world_claims(SAMPLE_DOMAIN, confidence=0.9)
    agent = next(c for c in claims if c.subject == "pick-up" and c.object == "clear" and c.relation.endswith("require"))
    assert agent.relation == "does_not_require"
    assert paired_relation(agent.relation) == "requires"


def test_declare_relations_pairs_both_directions():
    calls = []
    declare_relations(lambda relation, *, exclusive, paired_relation: calls.append((relation, exclusive, paired_relation)))
    assert len(calls) == len(ALL_RELATIONS)
    assert ("requires", False, "does_not_require") in calls
    assert ("does_not_require", False, "requires") in calls
    assert all(exclusive is False for _, exclusive, _ in calls)


def test_describe_falls_back_for_unknown_relations():
    assert describe("requires", "clear") == "requires 'clear' to be true beforehand"
    assert describe("color", "red") == "color 'red'"
