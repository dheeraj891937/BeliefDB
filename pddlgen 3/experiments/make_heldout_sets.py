"""Writes the fresh held-out problem sets for the BeliefDB v2 study (Domains/crane-memory/HeldoutDev,
HeldoutConfirm). Same problem names and rule roles as the original Heldout/ set, but new layouts
(extra cranes, tables and distractor blocks, longer plans). Verified with memory_experiment --verify-domain."""
from pathlib import Path

DOMAIN = Path(__file__).resolve().parents[1] / "Domains" / "crane-memory"


def problem(name, objects, init, goal):
    objs = "\n".join(f"    {' '.join(v)} - {k}" for k, v in objects.items() if v)
    return (f"(define (problem {name})\n  (:domain crane-memory)\n  (:objects\n{objs}\n  )\n  (:init\n"
            + "".join(f"    {i}\n" for i in init) + f"  )\n  (:goal (and\n    {goal}\n  ))\n)\n")


def clear_table(blocks, t):
    return [f"(ontable {b} {t})" for b in blocks] + [f"(clear {b})" for b in blocks]


DEV = {
    "H-marked-1": problem("dm1", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["m", "x", "y"]},
        ["(handempty c1)", "(handempty c2)", "(marked m)"] + clear_table(["m", "y"], "t2") + clear_table(["x"], "t1"),
        "(on x m)"),
    "H-marked-2": problem("dm2", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["m", "x", "y"]},
        ["(handempty c1)", "(marked m)"] + clear_table(["m", "x"], "t1") + clear_table(["y"], "t2"),
        "(on m y)"),
    "H-marked-3": problem("dm3", {"crane": ["c1"], "table": ["t1"], "block": ["a", "b", "m"]},
        ["(handempty c1)", "(marked m)"] + clear_table(["a", "b", "m"], "t1"),
        "(on a b)\n    (on b m)"),
    "H-flagged-1": problem("df1", {"crane": ["c1", "c2"], "table": ["t1", "t2", "t3"], "block": ["a", "b"]},
        ["(handempty c1)", "(handempty c2)", "(flagged t3)"] + clear_table(["a"], "t3") + clear_table(["b"], "t1"),
        "(on a b)"),
    "H-flagged-2": problem("df2", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["a", "b"]},
        ["(handempty c1)", "(flagged t2)"] + clear_table(["a", "b"], "t1"),
        "(ontable b t2)"),
    "H-flagged-3": problem("df3", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["a", "b", "c"]},
        ["(handempty c1)", "(flagged t2)"] + clear_table(["a"], "t2") + clear_table(["b", "c"], "t1"),
        "(on b c)"),
    "H-sealed-1": problem("ds1", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["s", "x", "y"]},
        ["(handempty c1)", "(handempty c2)", "(sealed s)"] + clear_table(["s", "y"], "t1") + clear_table(["x"], "t2"),
        "(on s x)"),
    "H-sealed-2": problem("ds2", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["s", "x", "y"]},
        ["(handempty c1)", "(sealed s)"] + clear_table(["s"], "t1") + clear_table(["x", "y"], "t2"),
        "(on x s)\n    (on y x)"),
    "H-sealed-3": problem("ds3", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["s", "x", "y"]},
        ["(handempty c1)", "(sealed s)", "(ontable x t1)", "(on s x)", "(clear s)"] + clear_table(["y"], "t2"),
        "(ontable s t2)"),
    "H-heavy-1": problem("dh1", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["h", "x"]},
        ["(handempty c1)", "(handempty c2)", "(heavy h)"] + clear_table(["h"], "t1") + clear_table(["x"], "t2"),
        "(on h x)"),
    "H-heavy-2": problem("dh2", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["h", "x", "y"]},
        ["(handempty c1)", "(heavy h)"] + clear_table(["h", "x"], "t1") + clear_table(["y"], "t2"),
        "(ontable h t2)"),
    "H-heavy-3": problem("dh3", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["h", "a", "b"]},
        ["(handempty c1)", "(handempty c2)", "(heavy-capable c2)", "(heavy h)"] + clear_table(["h", "b"], "t1")
        + clear_table(["a"], "t2"),
        "(on a h)\n    (on b a)"),
    "H-control-1": problem("dc1", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["a", "b", "c", "d"]},
        ["(handempty c1)", "(handempty c2)"] + clear_table(["a", "b"], "t1") + clear_table(["c", "d"], "t2"),
        "(on a b)\n    (on c d)\n    (on b c)"),
}

CONFIRM = {
    "H-marked-1": problem("cm1", {"crane": ["c1"], "table": ["t1", "t2", "t3"], "block": ["m", "p", "q", "r"]},
        ["(handempty c1)", "(marked m)"] + clear_table(["m"], "t3") + clear_table(["p", "q"], "t1") + clear_table(["r"], "t2"),
        "(on r m)"),
    "H-marked-2": problem("cm2", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["m", "p", "q"]},
        ["(handempty c1)", "(handempty c2)", "(marked m)"] + clear_table(["m", "q"], "t1") + clear_table(["p"], "t2"),
        "(on m q)"),
    "H-marked-3": problem("cm3", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["a", "b", "c", "m"]},
        ["(handempty c1)", "(marked m)"] + clear_table(["a", "m"], "t1") + clear_table(["b", "c"], "t2"),
        "(on c m)\n    (on a b)"),
    "H-flagged-1": problem("cf1", {"crane": ["c1"], "table": ["t1", "t2", "t3"], "block": ["a", "b", "c"]},
        ["(handempty c1)", "(flagged t2)"] + clear_table(["a"], "t2") + clear_table(["b"], "t1") + clear_table(["c"], "t3"),
        "(ontable a t3)"),
    "H-flagged-2": problem("cf2", {"crane": ["c1", "c2"], "table": ["t1", "t2", "t3"], "block": ["a", "b"]},
        ["(handempty c1)", "(handempty c2)", "(flagged t3)"] + clear_table(["a"], "t1") + clear_table(["b"], "t2"),
        "(ontable a t3)\n    (on b a)"),
    "H-flagged-3": problem("cf3", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["a", "b", "c"]},
        ["(handempty c1)", "(handempty c2)", "(flagged t1)"] + clear_table(["a", "b"], "t1") + clear_table(["c"], "t2"),
        "(on c b)"),
    "H-sealed-1": problem("cs1", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["s", "p", "q"]},
        ["(handempty c1)", "(sealed s)"] + clear_table(["s", "p"], "t1") + clear_table(["q"], "t2"),
        "(on s q)"),
    "H-sealed-2": problem("cs2", {"crane": ["c1", "c2"], "table": ["t1"], "block": ["s", "p", "q"]},
        ["(handempty c1)", "(handempty c2)", "(sealed s)"] + clear_table(["s", "p", "q"], "t1"),
        "(on p s)"),
    "H-sealed-3": problem("cs3", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["s", "p", "q"]},
        ["(handempty c1)", "(handempty c2)", "(sealed s)", "(ontable p t1)", "(on s p)", "(clear s)"] + clear_table(["q"], "t2"),
        "(ontable s t1)\n    (ontable q t1)"),
    "H-heavy-1": problem("ch1", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["h", "x", "y"]},
        ["(handempty c1)", "(heavy h)"] + clear_table(["h", "y"], "t1") + clear_table(["x"], "t2"),
        "(on x y)\n    (ontable h t2)"),
    "H-heavy-2": problem("ch2", {"crane": ["c1", "c2"], "table": ["t1", "t2"], "block": ["h", "x"]},
        ["(handempty c1)", "(handempty c2)", "(heavy h)", "(ontable x t1)", "(on h x)", "(clear h)"],
        "(ontable h t2)"),
    "H-heavy-3": problem("ch3", {"crane": ["c1"], "table": ["t1", "t2"], "block": ["h", "a", "b"]},
        ["(handempty c1)", "(heavy-capable c1)", "(heavy h)"] + clear_table(["h"], "t1") + clear_table(["a", "b"], "t2"),
        "(on h a)\n    (on b h)"),
    "H-control-1": problem("cc1", {"crane": ["c1"], "table": ["t1", "t2", "t3"], "block": ["a", "b", "c"]},
        ["(handempty c1)"] + clear_table(["a"], "t1") + clear_table(["b"], "t2") + clear_table(["c"], "t3"),
        "(on a b)\n    (ontable c t1)"),
}

if __name__ == "__main__":
    for folder, problems in (("HeldoutDev", DEV), ("HeldoutConfirm", CONFIRM)):
        out = DOMAIN / folder
        out.mkdir(exist_ok=True)
        for name, text in problems.items():
            (out / f"{name}.pddl").write_text(text, encoding="utf-8")
        print(folder, len(problems))
