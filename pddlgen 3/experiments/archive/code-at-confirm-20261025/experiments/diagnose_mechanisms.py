"""Mechanism diagnosis for the confirmatory results (exploratory; not pre-registered).

For every run it measures, from the PDDL of the FINAL selected model, which hidden rules are
actually implemented (and on which object), and joins that with the audit data (what was extracted
from each statement, what reached the prompt, what was asked and answered).

Evidence is separated from interpretation: this script only computes counts; the interpretation is
written in mechanism_diagnosis.md by hand.

    python experiments/diagnose_mechanisms.py [--experiment-id confirm-20261025]
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pddl_validation import remove_comments, strip_markdown_fence, _parse_sexpr  # noqa: E402

SCEN = ["S6-conflicting-timestamps", "S12-long-history", "S9-ambiguous-history"]


# ------------------------------------------------------------------ PDDL rule extraction
def lits(node):
    """Flatten (and ...)/(not ...) into (positive, predicate, args)."""
    if not isinstance(node, list) or not node or not isinstance(node[0], str):
        return []
    head = node[0].lower()
    if head == "and":
        return [x for c in node[1:] for x in lits(c)]
    if head == "not":
        inner = node[1] if len(node) > 1 else None
        if isinstance(inner, list) and inner and isinstance(inner[0], str):
            return [(False, inner[0].lower(), [a for a in inner[1:] if isinstance(a, str)])]
        return []
    if head in ("or", "imply", "forall", "exists", "when", "="):
        return []
    return [(True, head, [a for a in node[1:] if isinstance(a, str)])]


def actions(text: str):
    tree = _parse_sexpr(remove_comments(strip_markdown_fence(text)).strip())
    out = []
    for node in tree:
        if isinstance(node, list) and node and isinstance(node[0], str) and node[0].lower() == ":action":
            def kw(key):
                for i, t in enumerate(node[:-1]):
                    if isinstance(t, str) and t.lower() == key:
                        return node[i + 1]
                return None
            out.append({"name": node[1], "pre": lits(kw(":precondition")), "eff": lits(kw(":effect"))})
    return out


def rule_status(text: str) -> dict:
    acts = actions(text)
    stack_like = [a for a in acts if any(p and pred == "on" and len(args) == 2 for p, pred, args in a["eff"])]
    take_table = [a for a in acts if any((not p) and pred == "ontable" for p, pred, args in a["eff"])]
    put_table = [a for a in acts if any(p and pred == "ontable" for p, pred, args in a["eff"])]
    lift = [a for a in acts if any(p and pred == "holding" for p, pred, args in a["eff"])]

    def stack_rule(pred_name, correct_is_target):
        vals = []
        for a in stack_like:
            held, target = next(args for p, pred, args in a["eff"] if p and pred == "on")
            forbidden = [args[0] for p, pr, args in a["pre"] if (not p) and pr == pred_name and args]
            right, wrong = (target, held) if correct_is_target else (held, target)
            vals.append("both_objects" if (right in forbidden and wrong in forbidden)
                        else "correct" if right in forbidden else "wrong_object" if wrong in forbidden else "missing")
        if not vals:
            return "no_stack_action"
        if all(v == "correct" for v in vals):
            return "correct"
        if any(v == "both_objects" for v in vals):
            return "both_objects"          # over-restricted: also forbids stacking onto it
        if any(v == "wrong_object" for v in vals):
            return "wrong_object"
        if any(v == "correct" for v in vals):
            return "partial"
        # no stacking restriction: is the object instead handled through the lifting actions?
        via = any(pr == pred_name for a in lift for p, pr, args in a["pre"])
        return "via_lifting" if via else "missing"

    def table_rule(group):
        if not group:
            return "no_action"
        return "yes" if all(any((not p) and pr == "flagged" for p, pr, args in a["pre"]) for a in group) else \
               ("some" if any(any((not p) and pr == "flagged" for p, pr, args in a["pre"]) for a in group) else "no")

    return {
        "sealed": stack_rule("sealed", correct_is_target=False),     # sealed block must not be the one stacked
        "marked": stack_rule("marked", correct_is_target=True),      # nothing may go ON a marked block
        "flagged_pickup": table_rule(take_table),
        "flagged_putdown": table_rule(put_table),
        # marked blocks must remain movable: forbidding pick-up of a marked block is the over-generalisation
        "marked_blocks_lifting": "forbidden" if any(any((not p) and pr == "marked" for p, pr, args in a["pre"]) for a in lift) else "allowed",
    }


def fisher_two_sided(a, b, c, d):
    """Two-sided Fisher exact test for [[a,b],[c,d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    def prob(x):
        return comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    p0 = prob(a)
    return float(sum(prob(x) for x in range(max(0, r1 - (n - c1)), min(r1, c1) + 1) if prob(x) <= p0 + 1e-12))


# ------------------------------------------------------------------ data
def load(exp: Path, ws: Path):
    rows = []
    for f in sorted(glob.glob(str(exp / "S*" / "*" / "run*.json"))):
        if f.endswith(".audit.json"):
            continue
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        last = r["rounds"][-1]
        label = last["selected_model"]
        name = {"P1": "Parent1", "P2": "Parent2"}.get(label, label)
        text = (ws / r["entity_id"] / "PDDL" / "Round3" / f"{name}.domain.pddl").read_text(encoding="utf-8")
        rows.append({"run": r, "rules": rule_status(text), "score": last["target_accuracy"],
                     "failed": sorted(k for k, v in last["heldout"].items() if not v["match"] and k in r["target_problems"])})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment-id", default="confirm-20261025")
    args = ap.parse_args()
    exp = ROOT / "experiments" / "results" / args.experiment_id
    ws = ROOT / "experiments" / "workspaces" / args.experiment_id
    rows = load(exp, ws)
    out: dict = {}
    L = ["# Mechanism diagnosis — computed evidence (interpretation is in the report)", ""]

    def cond_rows(s, c):
        return [x for x in rows if x["run"]["scenario"] == s and x["run"]["condition"] == c]

    # --- A. what the final selected models implement
    L += ["## A. Rules implemented by the final selected model (parsed from its PDDL)", ""]
    out["A"] = {}
    for s, rules in (("S6-conflicting-timestamps", ["sealed"]), ("S12-long-history", ["sealed", "marked", "flagged_pickup", "flagged_putdown", "marked_blocks_lifting"]),
                     ("S9-ambiguous-history", ["flagged_pickup", "flagged_putdown"])):
        L += [f"**{s}**", "", "| rule | condition | " + " | ".join(["value counts"]) + " |", "|---|---|---|"]
        for rule in rules:
            for c in ("transcript", "beliefdb"):
                cnt = Counter(x["rules"][rule] for x in cond_rows(s, c))
                out["A"][f"{s}|{rule}|{c}"] = dict(cnt)
                L.append(f"| {rule} | {c} | {dict(cnt)} |")
        L.append("")

    # --- B. does the static rule status explain the held-out score? (validates the method)
    predicted = {"correct": 1.0, "both_objects": 0.5, "missing": 0.5, "wrong_object": 0.0, "via_lifting": 1.0, "partial": None}
    agree = Counter(); table = defaultdict(list)
    for x in rows:
        if x["run"]["scenario"] == "S6-conflicting-timestamps":
            st = x["rules"]["sealed"]; table[st].append(x["score"])
            if predicted.get(st) is not None:
                agree[abs(predicted[st] - x["score"]) < 1e-9] += 1
    L += ["## B. Validity check of the static analysis (S6, both conditions, 50 runs)", "",
          "Prediction from the model's rule alone: correct -> 1.0; also forbids stacking onto sealed -> 0.5 (fails H-sealed-2); no rule -> 0.5 "
          "(passes H-sealed-2 by default, fails H-sealed-1); rule on the wrong block -> 0.", "",
          "| sealed rule in final model | runs | observed target scores |", "|---|---|---|"]
    for st, v in sorted(table.items()):
        L.append(f"| {st} | {len(v)} | {dict(Counter(v))} |")
    L += ["", f"Predicted score matches the observed score in {agree[True]} of {agree[True] + agree[False]} runs with a predictable status."]
    out["B"] = {"agree": agree[True], "disagree": agree[False], "by_status": {k: dict(Counter(v)) for k, v in table.items()}}

    # --- C. S6 pipeline
    L += ["", "## C. S6 (contradicting statements) — BeliefDB pipeline per run", ""]
    pat = defaultdict(list)
    for x in cond_rows("S6-conflicting-timestamps", "beliefdb"):
        r = x["run"]; b1 = r["rounds"][0]["beliefdb"]
        rel = [h for h in r["history"] if h["relevant"]]
        claims = tuple(f"{h['validity']}: " + "; ".join(f"{c[0]} {c[1]} {c[2]}" + (" [CORRECTION]" if c[3] else "") for c in h["claims"]) for h in rel)
        conflict_q = [o for o in b1["oracle"] if o["question_key"].startswith("conflict")]
        pat[(claims, "conflict shown open in round 1: %s" % (b1["open_human_conflicts"] > 0),
             "conflict question asked: %s" % bool(conflict_q),
             "oracle answer == truth: %s" % (all(o["given"] == o["truthful"] for o in conflict_q) if conflict_q else None))].append(x["score"])
    L += ["| extraction | open conflict (round 1) | conflict question | answer truthful | runs | mean target | perfect runs |", "|---|---|---|---|---|---|---|"]
    out["C"] = []
    for k, v in sorted(pat.items(), key=lambda kv: -len(kv[1])):
        L.append(f"| {' / '.join(k[0])} | {k[1].split(': ')[1]} | {k[2].split(': ')[1]} | {k[3].split(': ')[1]} | {len(v)} | {sum(v)/len(v):.2f} | {sum(s >= 0.999 for s in v)} |")
        out["C"].append({"pattern": list(k), "runs": len(v), "scores": v})
    L += ["", "S6 final-model sealed-rule status by condition and score:", "", "| condition | sealed rule in model | runs | mean target |", "|---|---|---|---|"]
    for c in ("transcript", "beliefdb"):
        g = defaultdict(list)
        for x in cond_rows("S6-conflicting-timestamps", c):
            g[x["rules"]["sealed"]].append(x["score"])
        for k, v in sorted(g.items()):
            L.append(f"| {c} | {k} | {len(v)} | {sum(v)/len(v):.2f} |")
            out.setdefault("C_models", {})[f"{c}|{k}"] = {"runs": len(v), "scores": v}

    # --- D. S12 pipeline
    L += ["", "## D. S12 (long history with look-alike distractors) — BeliefDB pipeline", ""]
    ext = defaultdict(Counter); ret = defaultdict(Counter)
    for x in cond_rows("S12-long-history", "beliefdb"):
        r = x["run"]; b1 = r["rounds"][0]["beliefdb"]
        for h in r["history"]:
            if h["relevant"] or h["validity"] == "distractor":
                key = f"{h['validity']}: {h['text'][:60]}"
                ext[key][tuple(tuple(c[:3]) for c in h["claims"])] += 1
        for f in b1["facts"]:
            ret[f"{f['validity']}: {f['text'][:60]}"][("in_prompt" if f["retrieved_as_active"] else "not_in_prompt")] += 1
    L += ["| statement | claims extracted (counts over 25 runs) | reached the prompt (round 1) |", "|---|---|---|"]
    out["D"] = {}
    for key in ext:
        claims = "; ".join(f"{dict(Counter({', '.join(' '.join(c) for c in k): v}))}" for k, v in ext[key].items())
        L.append(f"| {key} | {claims} | {dict(ret[key])} |")
        out["D"][key] = {"claims": {str(k): v for k, v in ext[key].items()}, "retrieved": dict(ret[key])}
    qk = Counter(); cap = 0; tot = 0
    for x in cond_rows("S12-long-history", "beliefdb"):
        for rd in x["run"]["rounds"]:
            b = rd["beliefdb"]; tot += 1; cap += len(b["oracle"]) >= 3
            for o in b["oracle"]:
                qk[(o["question_key"], "truthful" if o["given"] == o["truthful"] else "WRONG", "determinate" if o["truthful"] != "3" else "not-sure")] += 1
    L += ["", f"Questions asked in S12 BeliefDB runs (rounds hitting the 3-question cap: {cap}/{tot}):", "", "| question | answer | truth determinate | count |", "|---|---|---|---|"]
    for k, v in sorted(qk.items(), key=lambda kv: -kv[1])[:12]:
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {v} |")
    out["D_questions"] = {"|".join(k): v for k, v in qk.items()}; out["D_cap_rounds"] = [cap, tot]
    # association: distractor-induced over-generalisation vs failing the object-grounding test
    L += ["", "S12: does forbidding pick-up of marked blocks (the distractor's claim) go with failing H-marked-2 (moving a marked block)?", "",
          "| condition | forbids lifting marked | fails H-marked-2 | ... | Fisher p |", "|---|---|---|---|---|"]
    for c in ("transcript", "beliefdb"):
        g = cond_rows("S12-long-history", c)
        a = sum(x["rules"]["marked_blocks_lifting"] == "forbidden" and "H-marked-2" in x["failed"] for x in g)
        b = sum(x["rules"]["marked_blocks_lifting"] == "forbidden" and "H-marked-2" not in x["failed"] for x in g)
        cc = sum(x["rules"]["marked_blocks_lifting"] == "allowed" and "H-marked-2" in x["failed"] for x in g)
        d = sum(x["rules"]["marked_blocks_lifting"] == "allowed" and "H-marked-2" not in x["failed"] for x in g)
        L.append(f"| {c} | forbidden: fail {a}, pass {b} | allowed: fail {cc}, pass {d} | | {fisher_two_sided(a, b, cc, d):.4f} |")
        out.setdefault("D_assoc", {})[c] = [a, b, cc, d]
    L += ["", "S12 failed target problems by condition (count of runs):", ""]
    for c in ("transcript", "beliefdb"):
        cnt = Counter(p for x in cond_rows("S12-long-history", c) for p in x["failed"])
        L.append(f"- {c}: {dict(cnt)}")
        out.setdefault("D_failed", {})[c] = dict(cnt)

    # --- E. S9
    L += ["", "## E. S9 (vague history)", ""]
    ext = Counter(); prompt_mentions = 0; qs = 0
    for x in cond_rows("S9-ambiguous-history", "beliefdb"):
        r = x["run"]
        for h in r["history"]:
            if h["relevant"]:
                ext[tuple(tuple(c[:3]) for c in h["claims"])] += 1
        gc = json.loads((ws / r["entity_id"] / "PDDL" / "Round1" / "round_input.json").read_text(encoding="utf-8"))["grounded_context"]
        prompt_mentions += any("flagged" in json.dumps(gc) for _ in [0])
        qs += sum(len(rd["beliefdb"]["oracle"]) for rd in r["rounds"])
    L += [f"- Claims extracted from the vague statement across the 15 BeliefDB runs: {dict(ext)}",
          f"- BeliefDB round-1 prompts that mention 'flagged' in the grounded context: {prompt_mentions}/15",
          f"- Clarification questions asked in S9 BeliefDB runs (45 rounds): {qs}", "",
          "| condition | flagged restriction on pick-up | flagged restriction on put-down | runs | mean target |", "|---|---|---|---|---|"]
    out["E"] = {"claims": {str(k): v for k, v in ext.items()}, "prompts_mentioning_flagged": prompt_mentions, "questions": qs}
    for c in ("transcript", "beliefdb"):
        g = defaultdict(list)
        for x in cond_rows("S9-ambiguous-history", c):
            g[(x["rules"]["flagged_pickup"], x["rules"]["flagged_putdown"])].append(x["score"])
        for k, v in sorted(g.items()):
            L.append(f"| {c} | {k[0]} | {k[1]} | {len(v)} | {sum(v)/len(v):.2f} |")
            out["E"][f"{c}|{k}"] = v
    pilot = ROOT / "experiments" / "results" / "benefit-full" / "S9-ambiguous-history" / "baseline"
    if pilot.exists():
        b = [json.loads(Path(f).read_text(encoding="utf-8"))["rounds"][-1]["target_accuracy"] for f in glob.glob(str(pilot / "run*.json")) if not f.endswith("audit.json")]
        L += ["", f"Pilot no-memory baseline for S9 (separate experiment, 5 runs): mean target {sum(b)/len(b):.2f}."]
        out["E"]["pilot_baseline"] = b
    # --- F. S12 BeliefDB: how the distractor-induced rule evolves over rounds
    L += ["", "## F. S12 BeliefDB: pick-up-forbids-marked over rounds (distractor-induced over-generalisation)", "",
          "| round | selected models forbidding lifting a marked block | prompt still carries the 'pick-up forbids marked' belief | grounded divergence questions about marked asked |",
          "|---|---|---|---|"]
    out["F"] = {}
    for rnd in (1, 2, 3):
        forb = carry = asked = n = 0
        for x in cond_rows("S12-long-history", "beliefdb"):
            r = x["run"]; n += 1; lab = r["rounds"][rnd - 1]["selected_model"]
            name = {"P1": "Parent1", "P2": "Parent2"}.get(lab, lab)
            text = (ws / r["entity_id"] / "PDDL" / f"Round{rnd}" / f"{name}.domain.pddl").read_text(encoding="utf-8")
            forb += rule_status(text)["marked_blocks_lifting"] == "forbidden"
            gc = json.loads((ws / r["entity_id"] / "PDDL" / f"Round{rnd}" / "round_input.json").read_text(encoding="utf-8"))["grounded_context"] or {}
            carry += any(b.get("subject") == "pick-up" and b.get("relation") == "forbids" and b.get("value") == "marked"
                         for b in gc.get("humanModelBeliefs") or [])
            asked += sum("marked" in o["question_key"] for o in r["rounds"][rnd - 1]["beliefdb"]["oracle"])
        L.append(f"| {rnd} | {forb}/{n} | {carry}/{n} | {asked} |")
        out["F"][str(rnd)] = {"forbid_lifting_marked": forb, "prompt_carries_belief": carry, "marked_questions": asked, "n": n}
    # --- G. control accuracy (over-restriction shows up here)
    L += ["", "## G. Control-problem accuracy by condition (final round; exploratory)", "", "| scenario | transcript | BeliefDB |", "|---|---|---|"]
    out["G"] = {}
    for s_ in SCEN:
        vals = {c: [x["run"]["rounds"][-1]["control_accuracy"] for x in cond_rows(s_, c)] for c in ("transcript", "beliefdb")}
        L.append(f"| {s_} | {sum(vals['transcript'])/len(vals['transcript']):.2f} | {sum(vals['beliefdb'])/len(vals['beliefdb']):.2f} |")
        out["G"][s_] = {c: sum(v) / len(v) for c, v in vals.items()}
    # --- H. S12 BeliefDB runs missing several rules at once
    L += ["", "## H. S12 BeliefDB: runs whose final model lacks several rules", "",
          "| run | rules missing in final model | questions in round 1 | round-1 questions at the cap (3) | final target |", "|---|---|---|---|---|"]
    out["H"] = []
    for x in cond_rows("S12-long-history", "beliefdb"):
        miss = [k for k, v in (("sealed", x["rules"]["sealed"] != "correct"), ("marked", x["rules"]["marked"] != "correct"),
                               ("flagged_pickup", x["rules"]["flagged_pickup"] != "yes"), ("flagged_putdown", x["rules"]["flagged_putdown"] != "yes")) if v]
        if len(miss) >= 2:
            q = len(x["run"]["rounds"][0]["beliefdb"]["oracle"])
            L.append(f"| {x['run']['run']} | {miss} | {q} | {q >= 3} | {x['score']:.2f} |")
            out["H"].append({"run": x["run"]["run"], "missing": miss, "q1": q, "score": x["score"]})
    # --- I. extra checks backing the interpretation
    L += ["", "## I. Supporting checks", ""]
    # I1 S9: does seeing the vague sentence change whether the model restricts put-down on flagged tables?
    def putdown_restricted(c):
        g = cond_rows("S9-ambiguous-history", c)
        return sum(x["rules"]["flagged_putdown"] in ("yes", "some") for x in g), len(g)
    (ta, tn), (ba, bn) = putdown_restricted("transcript"), putdown_restricted("beliefdb")
    L.append(f"- S9: final models restricting put-down on flagged tables: transcript {ta}/{tn}, BeliefDB {ba}/{bn} "
             f"(Fisher exact p = {fisher_two_sided(ta, tn - ta, ba, bn - ba):.4f}). The two conditions differ only in whether the vague sentence reaches the prompt.")
    out["I1"] = {"transcript": [ta, tn], "beliefdb": [ba, bn], "fisher_p": fisher_two_sided(ta, tn - ta, ba, bn - ba)}
    # I2 S12 gap with and without the distractor-affected problem
    def mean_excl(c, excl):
        g = cond_rows("S12-long-history", c); vals = []
        for x in g:
            tp = [p for p in x["run"]["target_problems"] if p not in excl]
            vals.append(sum(x["run"]["rounds"][-1]["heldout"][p]["match"] for p in tp) / len(tp))
        return sum(vals) / len(vals)
    full = mean_excl("beliefdb", []) - mean_excl("transcript", [])
    excl = mean_excl("beliefdb", ["H-marked-2"]) - mean_excl("transcript", ["H-marked-2"])
    fails = {c: sum(len(x["failed"]) for x in cond_rows("S12-long-history", c)) for c in ("transcript", "beliefdb")}
    m2 = {c: sum("H-marked-2" in x["failed"] for x in cond_rows("S12-long-history", c)) for c in ("transcript", "beliefdb")}
    L.append(f"- S12 failed target problems (run x problem): transcript {fails['transcript']}, BeliefDB {fails['beliefdb']} "
             f"(excess {fails['beliefdb'] - fails['transcript']}); H-marked-2 alone accounts for {m2['beliefdb'] - m2['transcript']} of the excess. "
             f"Mean difference BeliefDB - transcript: {full:+.3f} with all 7 target problems, {excl:+.3f} without H-marked-2.")
    out["I2"] = {"fails": fails, "marked2": m2, "gap_all": full, "gap_without_marked2": excl}
    # I3 S6 transcript runs that pass the sealed tests through an alternative rule: do the control tests catch them?
    alt = [x for x in cond_rows("S6-conflicting-timestamps", "transcript") if x["rules"]["sealed"] == "via_lifting"]
    L.append("- S6 transcript runs scoring 1.0 through an alternative sealed rule (sealed blocks need a heavy-capable crane to be lifted): "
             f"{len(alt)} runs; their control accuracy = {[round(x['run']['rounds'][-1]['control_accuracy'], 2) for x in alt]}.")
    out["I3"] = [x["run"]["rounds"][-1]["control_accuracy"] for x in alt]
    # I4 S12: belief state of the marked distractor vs the final model (needs BeliefDB with the stored entities)
    try:
        import requests
        tab = Counter()
        for x in cond_rows("S12-long-history", "beliefdb"):
            bs = requests.get(f"http://localhost:8081/api/v1/beliefs/entity/{x['run']['entity_id']}", timeout=20).json()
            h = [b for b in bs if b["perspective"] == "HUMAN_MODEL" and b["subject"] == "pick-up" and b["value"] == "marked"]
            state = ("distractor archived, true belief confirmed" if any(b["relation"] == "forbids" and b["status"] == "ARCHIVED" for b in h)
                     else "distractor active, true belief set aside as CONFLICTING" if any(b["status"] == "CONFLICTING" for b in h)
                     else "distractor active, never questioned")
            tab[(state, x["rules"]["marked_blocks_lifting"])] += 1
        L += ["", "BeliefDB state of the 'pick-up forbids marked' distractor (queried from BeliefDB) vs final model:", "",
              "| belief state at the end of the run | final model lifting of marked blocks | runs |", "|---|---|---|"]
        L += [f"| {k[0]} | {k[1]} | {v} |" for k, v in sorted(tab.items())]
        out["I4"] = {f"{k[0]}|{k[1]}": v for k, v in tab.items()}
    except Exception as exc:  # BeliefDB not running: leave the section out rather than fail
        L += ["", f"(belief-state cross-tab skipped: {exc})"]
    # --- J. sensitivity: accuracy over ALL 13 held-out problems (targets + controls), same permutation test
    import numpy as np
    rng = np.random.default_rng(4242)
    L += ["", "## J. Sensitivity analysis (exploratory): accuracy over all 13 held-out problems", "",
          "| scenario | BeliefDB mean (n) | transcript mean (n) | Δ | p (permutation, 100k) | same conclusion as target-only? |", "|---|---|---|---|---|---|"]
    out["J"] = {}
    for s_ in SCEN:
        arr = {c: np.array([sum(v["match"] for v in x["run"]["rounds"][-1]["heldout"].values()) / 13 for x in cond_rows(s_, c)]) for c in ("beliefdb", "transcript")}
        a, b = arr["beliefdb"], arr["transcript"]; pooled = np.concatenate([a, b]); obs = abs(a.mean() - b.mean()); hits = 0
        for _ in range(10):
            idx = np.argsort(rng.random((10_000, len(pooled))), axis=1); pm = pooled[idx]
            hits += int((np.abs(pm[:, :len(a)].mean(1) - pm[:, len(a):].mean(1)) >= obs - 1e-12).sum())
        pv = (hits + 1) / 100_001
        tgt_sign = np.sign(np.mean([x["score"] for x in cond_rows(s_, "beliefdb")]) - np.mean([x["score"] for x in cond_rows(s_, "transcript")]))
        L.append(f"| {s_} | {a.mean():.3f} ({len(a)}) | {b.mean():.3f} ({len(b)}) | {a.mean() - b.mean():+.3f} | {pv:.4f} | "
                 f"{'yes' if np.sign(a.mean() - b.mean()) == tgt_sign and pv < 0.05 else 'direction/significance differs'} |")
        out["J"][s_] = {"beliefdb": float(a.mean()), "transcript": float(b.mean()), "p": pv}
    (exp / "verification").mkdir(exist_ok=True)
    (exp / "verification" / "mechanism_data.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    (exp / "verification" / "mechanism_data.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
