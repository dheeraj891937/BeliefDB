from __future__ import annotations

import belief_metrics as m
import belief_v2
import config
import main as pipeline
from interfaces import Claim, StatementParse


def run_with(presented=(), facts=(), answered=(), history=()):
    return {"status": "complete", "history": list(history), "rounds": [{"beliefdb": {
        "presented_beliefs": list(presented), "facts": list(facts), "answered_claims": list(answered)}}]}


def belief(truth, conf=0.9, origin="history"):
    return {"origin": origin, "truth": truth, "confidence": conf}


def test_precision_excludes_query_beliefs_and_indeterminate_truth():
    r = run_with(presented=[belief(True), belief(False), belief(None), belief(True, origin="query")])
    assert m.precision_counts(r) == (1, 2)


def test_coverage_counts_only_relevant_valid_facts_and_all_delivery_forms():
    fact = lambda **kw: {"relevant": True, "validity": "current", "retrieved_as_active": False,
                         "shown_as_unresolved_conflict": False, "shown_raw": False, "rule": "flagged", **kw}
    r = run_with(facts=[fact(retrieved_as_active=True), fact(shown_raw=True), fact(rule="marked"),
                        fact(validity="outdated"), fact(relevant=False, validity="irrelevant")],
                 answered=[{"value": "marked"}])
    flags = m.coverage_flags(r)
    assert flags == [{"structured": True, "any": True}, {"structured": False, "any": True},
                     {"structured": False, "any": True}]


def test_calibration_perfect_and_overconfident():
    assert m.calibration([(0.95, 1)] * 4)["ece"] == 0.05
    bad = m.calibration([(0.95, 0)] * 2 + [(0.95, 1)] * 2)
    assert bad["ece"] == 0.45 and bad["brier"] > 0.4
    assert m.calibration([])["n"] == 0


def test_scope_stats_only_for_runs_that_recorded_analysis():
    h = [{"validity": "distractor", "relevant": False, "analysis": {"status": "out_of_scope"}},
         {"validity": "current", "relevant": True, "analysis": {"status": "structured"}},
         {"validity": "current", "relevant": True}]
    assert m.scope_stats(run_with(history=h)) == {"distractors": 1, "distractors_excluded": 1, "relevant": 1, "relevant_excluded": 0}


def _project():
    return {"beliefdb": {}}


def parsed(scope, claims=(), relevant=True):
    return StatementParse(claims=tuple(claims), scope=scope, domain_relevant=relevant,
                          mentioned_predicates=("marked",), relation_hint="forbids")


def test_scope_policy(monkeypatch):
    for f in config.BELIEFDB_V2_FLAGS:
        monkeypatch.setattr(config, f"BELIEFDB_V2_{f}", f in ("SCOPE", "HYBRID", "CALIBRATE"))
    claim = Claim("stack", "forbids", "marked", 0.8, False)
    p = _project()
    out, rec = pipeline._apply_scope_policy(p, "t", [claim], parsed("other_system", [claim]), None, "s1")
    assert out == [] and rec["status"] == "out_of_scope" and "unstructured" not in p["beliefdb"]
    out, rec = pipeline._apply_scope_policy(p, "t", [claim], parsed("unclear", [claim]), None, "s1")
    assert out[0].confidence == belief_v2.calibration()["unclear"]
    assert p["beliefdb"]["belief_meta"]["stack|forbids|marked"]["category"] == "unclear"
    out, rec = pipeline._apply_scope_policy(p, "t", [claim], parsed("this_domain", [claim]), None, "s1")
    assert out[0].confidence == belief_v2.calibration()["in_scope"] and rec["status"] == "structured"
    out, rec = pipeline._apply_scope_policy(p, "vague", [], parsed("this_domain"), None, "s1")
    assert out == [] and rec["status"] == "unstructured" and len(p["beliefdb"]["unstructured"]) == 1
    out, rec = pipeline._apply_scope_policy(p, "chatter", [], parsed("unrelated", relevant=False), None, "s1")
    assert len(p["beliefdb"]["unstructured"]) == 1
