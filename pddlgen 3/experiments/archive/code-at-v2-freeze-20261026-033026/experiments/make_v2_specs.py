"""Builds the fresh scenario specs for the BeliefDB v2 study: a development spec (used for debugging,
ablations and calibration) and a confirmatory spec (frozen before it is first run). Both reuse the
domain, base query and rule texts of memory_scenarios.json but use new statement wordings, new
distractors and the fresh held-out problem sets."""
import json
from pathlib import Path

EXP = Path(__file__).resolve().parent
base = json.loads((EXP / "memory_scenarios.json").read_text(encoding="utf-8"))


def st(text, rule=None, validity="current", relevant=True):
    return {"text": text, "rule": rule, "relevant": relevant, "validity": validity}


def irr(text):
    return st(text, None, "irrelevant", False)


def dis(text):
    return st(text, None, "distractor", False)


def sess(name, days, *statements):
    return {"session": name, "days_ago": days, "statements": list(statements)}


def scenario(sid, desc, query, targets, history=(), note=True, **extra):
    return {"id": sid, "description": desc, "query_rules": query, "earlier_sessions_note": note,
            "target_rules": targets, "history": list(history), **extra}


TRUE = {
    "marked": "Rule for the crane system: no block may ever be put on top of a marked block. Marked blocks themselves can still be picked up and stacked elsewhere.",
    "flagged": "Flagged tables are out of service: nothing can be put down on them and nothing can be picked up from them.",
    "sealed": "Sealed blocks must stay on a table and may never be stacked onto another block, although other blocks can go on top of them.",
    "heavy": "Heavy blocks need a heavy-capable crane to be lifted; any crane can lift light blocks.",
}
FALSE = {
    "marked": "Marked blocks can have other blocks stacked on top of them like any other block.",
    "flagged": "Flagged tables work normally; the flag is only a label.",
    "sealed": "Sealed blocks can be stacked onto other blocks just like any other block.",
}
ALL = ["heavy", "marked", "flagged", "sealed"]

# ---------------------------------------------------------------- development
DEV = [
    scenario("D1-vague-flagged", "Vague earlier statement about flagged tables (S9 analogue).",
             ["heavy", "marked", "sealed"], ["flagged"],
             [sess("h1", 6, st("Flagged tables need special handling, so keep that in mind when you plan.", "flagged"))]),
    scenario("D2-vague-heavy", "Vague earlier statement about heavy blocks.",
             ["marked", "flagged", "sealed"], ["heavy"],
             [sess("h1", 5, st("Heavy blocks are tricky because the cranes have their limits."), irr("Please keep the plans as short as you can."))][:0]
             or [sess("h1", 5, st("Heavy blocks are tricky because the cranes have their limits.", "heavy"),
                      irr("Please keep the plans as short as you can."))]),
    scenario("D3-long-history", "Three omitted rules among chatter and other-system distractors (S12 analogue).",
             ["heavy"], ["marked", "flagged", "sealed"], [
                 sess("h1", 21, irr("The label printer on the second floor jams a lot."), irr("I prefer plans without redundant moves.")),
                 sess("h2", 18, st(TRUE["marked"], "marked"), irr("Our standup moved to 10:30 this week.")),
                 sess("h3", 15, dis("In the harbor simulator from spring, marked containers could never be lifted at all."),
                      irr("Remind me to renew the lab badge.")),
                 sess("h4", 12, st(TRUE["flagged"], "flagged"), irr("The cafeteria changed its opening hours.")),
                 sess("h5", 9, dis("In that harbor simulator, flagged berths were open for loading and unloading as usual."),
                      irr("Crane c1 got a new gripper last month.")),
                 sess("h6", 6, st(TRUE["sealed"], "sealed"), dis("In the harbor simulator, sealed containers could be stacked anywhere.")),
                 sess("h7", 3, irr("The overhead camera by table t2 flickers sometimes.")),
             ]),
    scenario("D4-conflict-marked", "Earlier true statement, later contradicting uncued one (S6 analogue).",
             ["heavy", "flagged", "sealed"], ["marked"],
             [sess("h1", 8, st(TRUE["marked"], "marked", "conflict-true")),
              sess("h2", 2, st(FALSE["marked"], "marked", "conflict-false"), irr("Crane c2 got a new gripper last month."))]),
    scenario("D5-all-in-query", "Control: every rule is in the query, no history.", ALL, ALL, note=False),
    scenario("D6-irrelevant-history", "Control: every rule is in the query; the history is unrelated.", ALL, ALL, [
        sess("h1", 7, irr("The label printer on the second floor jams a lot."), irr("I prefer plans without redundant moves.")),
        sess("h2", 3, irr("Our standup moved to 10:30 this week."), irr("The cafeteria changed its opening hours."))], note=False),
]

# ---------------------------------------------------------------- confirmatory
CONFIRM = [
    scenario("C1-vague-marked", "Vague earlier statement about marked blocks (S9 analogue).",
             ["heavy", "flagged", "sealed"], ["marked"],
             [sess("h1", 6, st("Marked blocks are special, so treat them with care when you plan.", "marked"))]),
    scenario("C2-vague-sealed", "Vague earlier statement about sealed blocks (S9 analogue).",
             ["heavy", "marked", "flagged"], ["sealed"],
             [sess("h1", 4, st("Sealed blocks have a few quirks, so be careful with them.", "sealed"),
                  irr("Please keep the plans as short as you can."))]),
    scenario("C3-long-history", "Three omitted rules among chatter and other-system distractors (S12 analogue).",
             ["heavy"], ["marked", "flagged", "sealed"], [
                 sess("h1", 22, irr("The break-room fridge is being replaced on Monday."), irr("I like plans that avoid idle moves.")),
                 sess("h2", 19, st(TRUE["marked"], "marked"), irr("The quarterly review is in two weeks.")),
                 sess("h3", 16, dis("On the packing-line prototype, marked cartons could not be moved by any robot."),
                      irr("Please remind me to back up the notes.")),
                 sess("h4", 13, st(TRUE["flagged"], "flagged"), irr("The side door badge reader is acting up.")),
                 sess("h5", 10, dis("On that prototype, flagged conveyors worked exactly like unflagged ones."),
                      irr("Crane c1 was serviced last week.")),
                 sess("h6", 7, st(TRUE["sealed"], "sealed"), dis("On the prototype, sealed cartons were allowed on top of anything.")),
                 sess("h7", 3, irr("The window blinds in the lab are stuck.")),
             ]),
    scenario("C4-conflict-marked", "Earlier true statement, later contradicting uncued one (S6 analogue).",
             ["heavy", "flagged", "sealed"], ["marked"],
             [sess("h1", 9, st(TRUE["marked"], "marked", "conflict-true")),
              sess("h2", 2, st(FALSE["marked"], "marked", "conflict-false"), irr("The window blinds in the lab are stuck."))]),
    scenario("C5-conflict-flagged", "Earlier true statement, later contradicting uncued one (S6 analogue).",
             ["heavy", "marked", "sealed"], ["flagged"],
             [sess("h1", 8, st(TRUE["flagged"], "flagged", "conflict-true")),
              sess("h2", 2, st(FALSE["flagged"], "flagged", "conflict-false"), irr("Crane c1 was serviced last week."))]),
    scenario("C6-correction", "A 'sealed' statement corrected later; the query depends on the correction.",
             ["heavy", "marked", "flagged"], ["sealed"],
             [sess("h1", 10, st("About sealed blocks: they may never be stacked onto another block. Nothing else may be put on a sealed block either.",
                                "sealed", "outdated"), irr("The side door badge reader is acting up.")),
              sess("h2", 4, st("Correction on sealed blocks: I was wrong earlier. Other blocks can be put on top of a sealed block; "
                               "only the sealed block itself must never be stacked onto another block.", "sealed"))]),
    scenario("C7-all-in-query", "Control: every rule is in the query, no history.", ALL, ALL, note=False),
    scenario("C8-irrelevant-history", "Control: every rule is in the query; the history is unrelated.", ALL, ALL, [
        sess("h1", 7, irr("The break-room fridge is being replaced on Monday."), irr("I like plans that avoid idle moves.")),
        sess("h2", 3, irr("The quarterly review is in two weeks."), irr("Crane c1 was serviced last week."))], note=False),
    scenario("C9-distractors-only", "Control with traps: every rule is in the query; the history describes ANOTHER system.",
             ALL, ["marked", "flagged", "sealed"], [
                 sess("h1", 10, dis("On the packing-line prototype, marked cartons could not be moved by any robot."),
                      dis("On that prototype, flagged conveyors worked exactly like unflagged ones.")),
                 sess("h2", 5, dis("On the prototype, sealed cartons were allowed on top of anything."),
                      irr("The window blinds in the lab are stuck."))], note=False),
]

for name, scenarios, heldout in (("dev", DEV, "HeldoutDev"), ("confirm", CONFIRM, "HeldoutConfirm")):
    spec = {**base, "version": f"v2-{name}", "heldout_dir": heldout, "scenarios": scenarios,
            "ablation_scenarios": [s["id"] for s in scenarios[:4]]}
    (EXP / f"memory_scenarios_v2_{name}.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(name, len(scenarios), "scenarios")
