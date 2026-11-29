"""Objective PDDL accuracy evaluation using Fast Downward.

Gemini is used to GENERATE candidate PDDL domains.

Fast Downward is used to EVALUATE those domains objectively against
the benchmark test cases and the ground-truth domain.

For every candidate:

    candidate domain + testcase
              ↓
        Fast Downward
              ↓
       SOLVED / UNSOLVED
              ↓
    compare with ground truth
              ↓
        match / mismatch
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Any

import config
from json_utils import save_json, utc_now
from pddl_validation import remove_comments
from storage import list_testcase_files, relative


def _load_true_model(paths: config.DomainPaths) -> str:
    """Load and validate the ground-truth PDDL domain."""

    if not paths.true_model_file.exists():
        raise RuntimeError(
            f"{relative(paths.true_model_file)} is missing; "
            "accuracy cannot be computed."
        )

    text = paths.true_model_file.read_text(
        encoding="utf-8"
    ).strip()

    if not remove_comments(text).strip():
        raise RuntimeError(
            f"{relative(paths.true_model_file)} contains no actual PDDL. "
            "A ground-truth domain is required."
        )

    return text


# Optional tie-break among candidates with the same selection accuracy (BeliefDB v2 SELECT):
# (paths, round_number, {label: domain file}) -> {label: score}. None (the default) scores every
# candidate 0, which leaves the original ordering (match count, then label) unchanged.
SELECTION_TIEBREAK: Callable[[Any, int, dict[str, Path]], dict[str, float]] | None = None


def _accuracy_file(
    paths: config.DomainPaths,
    round_number: int,
) -> Path:
    """Return the JSON file where this round's accuracy is stored."""

    return paths.log_dir / f"Round{round_number}_accuracy.json"


def _problem_id(path: Path) -> str:
    """Convert p01.pddl -> P01."""

    stem = path.stem

    match = re.fullmatch(
        r"p(\d+)",
        stem,
        flags=re.IGNORECASE,
    )

    if match:
        return f"P{int(match.group(1)):02d}"

    return stem.upper()


def _problem_domain_name(problem_file: Path) -> str | None:
    """Return the domain name a problem file refers to via (:domain X)."""

    text = problem_file.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"\(\s*:domain\s+([^\s()]+)\s*\)", text, re.IGNORECASE)
    return match.group(1) if match else None


def _run_fast_downward(
    domain_file: Path,
    problem_file: Path,
    log_file: Path,
) -> tuple[str, list[str], str]:
    """Run Fast Downward on a domain whose name is aligned to the problem.

    Generated domains pick their own (domain NAME). Fast Downward aborts
    with exit code 31 if it differs from the problem's (:domain NAME), which
    made every candidate score ERROR. The name is irrelevant to behaviour,
    so evaluate a temporary copy with the problem's name.
    """

    wanted = _problem_domain_name(problem_file)
    text = domain_file.read_text(encoding="utf-8")

    if wanted:
        text = re.sub(
            r"(\(\s*define\s*\(\s*domain\s+)[^\s()]+",
            lambda m: m.group(1) + wanted,
            text,
            count=1,
            flags=re.IGNORECASE,
        )

    problem_text = problem_file.read_text(encoding="utf-8", errors="replace")
    key = (
        hashlib.sha256(text.encode("utf-8")).hexdigest(),
        hashlib.sha256(problem_text.encode("utf-8")).hexdigest(),
        config.PLANNER_TIMEOUT,
    )
    cached = _RESULTS.get(key)
    if cached is None:
        # Each run gets its own working directory: Fast Downward writes
        # output.sas and sas_plan into the cwd, so concurrent runs must not share one.
        with tempfile.TemporaryDirectory() as tmp:
            patched = Path(tmp) / domain_file.name
            patched.write_text(text, encoding="utf-8")
            cached = _run_fast_downward_raw(patched, problem_file.resolve(), log_file, cwd=Path(tmp))
        with _RESULTS_LOCK:
            _RESULTS[key] = cached
    else:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text(cached[2], encoding="utf-8")
    status, plan, output = cached
    return status, list(plan), output


# Planner results are deterministic for a given (domain text, problem text, timeout):
# the true model is re-checked on the same problems every round and preserved
# parents are re-evaluated unchanged, so each distinct pair is solved once per process.
_RESULTS: dict[tuple[str, str, int], tuple[str, list[str], str]] = {}
_RESULTS_LOCK = threading.Lock()


def prefetch(jobs: list[tuple[Path, Path, Path]]) -> None:
    """Runs (domain, problem, log_file) planner jobs in parallel to fill the result
    cache; the sequential evaluation loops then read results instead of waiting."""
    pending = [job for job in jobs if job[0].exists() and job[1].exists()]
    if len(pending) < 2 or config.PLANNER_WORKERS < 2:
        return
    with ThreadPoolExecutor(max_workers=config.PLANNER_WORKERS) as pool:
        list(pool.map(lambda job: _run_fast_downward(*job), pending))


def _run_fast_downward_raw(
    domain_file: Path,
    problem_file: Path,
    log_file: Path,
    cwd: Path | None = None,
) -> tuple[str, list[str], str]:
    """
    Run Fast Downward for one domain/problem pair.

    Returns:

        status:
            SOLVED
            UNSOLVABLE
            ERROR
            TIMEOUT

        plan:
            Action sequence if a plan was found.

        output:
            Full planner output.
    """

    planner = config.FAST_DOWNWARD_PATH

    if not planner.exists():
        raise RuntimeError(
            f"Fast Downward was not found at:\n{planner}\n\n"
            "Make sure the downward/ directory exists in the "
            "project root."
        )

    command = [
        "python3",
        str(planner),
        str(domain_file),
        str(problem_file),
        "--search",
        "astar(lmcut())",
    ]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=config.PLANNER_TIMEOUT,
            cwd=cwd or config.ROOT,
        )

        output = (
            (completed.stdout or "")
            + "\n"
            + (completed.stderr or "")
        )

        # Save the complete planner output so failed cases
        # can be inspected later.
        log_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        log_file.write_text(
            output,
            encoding="utf-8",
        )

    except subprocess.TimeoutExpired as exc:
        # TimeoutExpired carries bytes even with text=True.
        def _text(value: object) -> str:
            if isinstance(value, bytes):
                return value.decode("utf-8", errors="replace")
            return value or ""

        output = (
            _text(exc.stdout)
            + "\n"
            + _text(exc.stderr)
            + "\nPLANNER TIMEOUT"
        )

        log_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        log_file.write_text(
            output,
            encoding="utf-8",
        )

        return "TIMEOUT", [], output

    # Fast Downward reports this when it finds a plan.
    if "Solution found!" in output:
        return (
            "SOLVED",
            _extract_plan(output),
            output,
        )

    # Fast Downward reports one of these when no plan exists.
    unsolvable_markers = (
        "Search stopped without finding a solution",
        "No solution found",
        "unsolvable",
    )

    if any(
        marker.lower() in output.lower()
        for marker in unsolvable_markers
    ):
        return "UNSOLVABLE", [], output

    return "ERROR", [], output


def _extract_plan(output: str) -> list[str]:
    """
    Extract the action sequence from Fast Downward's output.

    We keep the raw PDDL action strings because these are useful
    when the user wants to inspect what a matched testcase did.
    """

    plan: list[str] = []
    collecting = False

    for raw_line in output.splitlines():
        line = raw_line.strip()

        # Lines carry a "[t=..s, ..KB]" prefix.
        if line.endswith("Solution found!"):
            collecting = True
            continue

        if not collecting:
            continue

        if "Plan length:" in line:
            break

        # Plan lines look like "stack c1 a b (1)".
        match = re.fullmatch(r"([^\s\[(][^()]*?)\s+\(\d+\)", line)
        if match:
            plan.append(f"({match.group(1)})")

    return plan


def _evaluate_ground_truth(
    paths: config.DomainPaths,
    testcase_paths: list[Path],
    round_number: int,
) -> dict[str, bool]:
    """
    Run the TRUE domain through Fast Downward for every testcase.

    This establishes the objective ground truth:

        P01 -> True
        P02 -> False
        ...

    The result is recomputed for every round.
    """

    print(
        "\nChecking ground-truth domain with Fast Downward..."
    )

    expected: dict[str, bool] = {}

    # Keep ground-truth logs separate from candidate logs.
    gt_log_dir = (
        paths.log_dir
        / f"Round{round_number}_ground_truth"
    )

    for testcase_path in testcase_paths:
        problem_id = _problem_id(testcase_path)

        log_file = gt_log_dir / f"{problem_id}.log"

        status, _, _ = _run_fast_downward(
            domain_file=paths.true_model_file,
            problem_file=testcase_path,
            log_file=log_file,
        )

        if status == "SOLVED":
            expected[problem_id] = True

        elif status == "UNSOLVABLE":
            expected[problem_id] = False

        else:
            raise RuntimeError(
                f"Fast Downward could not establish the ground "
                f"truth for {problem_id}: {status}. "
                f"See {relative(log_file)}"
            )

        print(
            f"  {problem_id}: "
            f"{'SOLVED' if expected[problem_id] else 'UNSOLVABLE'}"
        )

    return expected


def evaluate_round(
    *,
    paths: config.DomainPaths,
    round_number: int,
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Evaluate every candidate using Fast Downward.

    Round 1:

        C1 ... C6

    Later rounds:

        P1, P2 + C1 ... C6

    No Gemini calls are made here.
    """

    # Make sure the ground-truth domain exists and contains PDDL.
    _load_true_model(paths)

    # ---------------------------------------------------------------
    # STEP 0:
    # Load all benchmark test cases.
    #
    # This was previously missing, which caused:
    #
    #     name 'testcase_paths' is not defined
    #
    # We also sort numerically so that:
    #
    #     P01, P02, P03, ..., P15
    #
    # appear in the expected order instead of:
    #
    #     P01, P10, P11, ..., P02
    # ---------------------------------------------------------------

    testcase_paths = list_testcase_files(paths)

    testcase_paths.sort(
        key=lambda path: int(
            re.search(
                r"\d+",
                path.stem,
            ).group()
        )
    )

    if not testcase_paths:
        raise RuntimeError(
            f"No test cases found under "
            f"{relative(paths.testcase_dir)}/."
        )

    # ---------------------------------------------------------------
    # STEP 1:
    # Establish the expected solvability of every testcase using
    # the ground-truth PDDL domain.
    # ---------------------------------------------------------------

    jobs = [
        (paths.true_model_file, testcase_path,
         paths.log_dir / f"Round{round_number}_ground_truth" / f"{_problem_id(testcase_path)}.log")
        for testcase_path in testcase_paths
    ]
    for candidate in candidates:
        label = str(candidate["label"])
        file_label = {"P1": "Parent1", "P2": "Parent2"}.get(label, label)
        domain_path = paths.pddl_dir / f"Round{round_number}" / f"{file_label}.domain.pddl"
        jobs += [
            (domain_path, testcase_path,
             paths.log_dir / f"Round{round_number}_planner" / label / f"{_problem_id(testcase_path)}.log")
            for testcase_path in testcase_paths
        ]
    prefetch(jobs)

    expected = _evaluate_ground_truth(
        paths=paths,
        testcase_paths=testcase_paths,
        round_number=round_number,
    )

    per_candidate: dict[str, dict[str, Any]] = {}

    # ---------------------------------------------------------------
    # STEP 2:
    # Evaluate every candidate against every testcase.
    # ---------------------------------------------------------------

    for candidate in candidates:
        label = str(candidate["label"])

        print(
            f"\nEvaluating {label} against the ground truth "
            f"({len(testcase_paths)} test case(s))..."
        )

        # -----------------------------------------------------------
        # Candidate filename handling
        #
        # New candidates are stored as:
        #
        #     C1.domain.pddl
        #     C2.domain.pddl
        #     ...
        #
        # Preserved parents are stored as:
        #
        #     Parent1.domain.pddl
        #     Parent2.domain.pddl
        #
        # But the evaluation system calls them P1/P2.
        # -----------------------------------------------------------

        if label == "P1":
            filename_label = "Parent1"

        elif label == "P2":
            filename_label = "Parent2"

        else:
            filename_label = label

        round_dir = (
            paths.pddl_dir
            / f"Round{round_number}"
        )

        candidate_domain_path = (
            round_dir
            / f"{filename_label}.domain.pddl"
        )

        # The candidate file should already have been written
        # by the generation/storage stage.
        if not candidate_domain_path.exists():
            raise RuntimeError(
                f"Candidate file not found: "
                f"{relative(candidate_domain_path)}"
            )

        testcase_records: list[dict[str, Any]] = []
        matched: list[str] = []

        # Candidate-specific planner logs.
        result_log_dir = (
            paths.log_dir
            / f"Round{round_number}_planner"
            / label
        )

        for testcase_path in testcase_paths:
            problem_id = _problem_id(testcase_path)

            print(
                f"  {problem_id}: running Fast Downward...",
                end=" ",
                flush=True,
            )

            log_file = (
                result_log_dir
                / f"{problem_id}.log"
            )

            status, plan, _ = _run_fast_downward(
                domain_file=candidate_domain_path,
                problem_file=testcase_path,
                log_file=log_file,
            )

            candidate_solvable = (
                status == "SOLVED"
            )

            expected_solvable = (
                expected[problem_id]
            )

            # A testcase matches when the candidate agrees
            # with the ground-truth domain on solvability.
            matches = (
                status in {
                    "SOLVED",
                    "UNSOLVABLE",
                }
                and candidate_solvable
                == expected_solvable
            )

            if matches:
                matched.append(problem_id)

            if status == "SOLVED":
                display_status = "SOLVED"

            elif status == "UNSOLVABLE":
                display_status = "UNSOLVABLE"

            else:
                display_status = status

            print(
                f"{display_status}"
                + (" ✓" if matches else " ✗")
            )

            testcase_records.append(
                {
                    "problem_file": relative(
                        testcase_path
                    ),
                    "problem_id": problem_id,
                    "expected_solvable": (
                        expected_solvable
                    ),
                    "candidate_solvable": (
                        candidate_solvable
                    ),
                    "planner_status": status,
                    "matches_ground_truth": matches,
                    "candidate_plan": plan,
                    "planner_log": relative(
                        log_file
                    ),
                }
            )

        per_candidate[label] = {
            "description": candidate.get(
                "description",
                "",
            ),
            "testcases": testcase_records,
            "matched_testcases": matched,
            "matched_plan_ids": matched,
            "match_count": len(matched),
            "total_testcases": len(testcase_paths),
        }

        # Show the actual matched plans immediately.
        # This makes it easy to see which benchmark problems
        # each candidate reproduced correctly.
        print(
            f"  → {label}: "
            f"{len(matched)} plan(s) matched"
            + (
                f" ({', '.join(matched)})"
                if matched
                else " (None)"
            )
        )

    # ---------------------------------------------------------------
    # STEP 3:
    # Rank candidates by behavioral accuracy.
    # ---------------------------------------------------------------

    # Among the candidates with the best match count, an optional belief-consistency score
    # breaks ties before the label does (0 for every candidate when no tie-break is set).
    top = max(data["match_count"] for data in per_candidate.values())
    tied = {
        label: paths.pddl_dir / f"Round{round_number}"
        / f"{ {'P1': 'Parent1', 'P2': 'Parent2'}.get(label, label) }.domain.pddl"
        for label, data in per_candidate.items() if data["match_count"] == top
    }
    scores = SELECTION_TIEBREAK(paths, round_number, tied) if SELECTION_TIEBREAK and len(tied) > 1 else {}
    for label, data in per_candidate.items():
        data["belief_consistency"] = float(scores.get(label, 0.0))

    # Same tie-break as select_parents (then later label wins, so preserved parents
    # P1/P2 outrank equally scoring new candidates), so rank 1 is always the
    # first chosen parent.
    ranking = sorted(
        per_candidate.items(),
        key=lambda kv: (
            kv[1]["match_count"],
            kv[1]["belief_consistency"],
            kv[0],
        ),
        reverse=True,
    )

    for rank, (label, data) in enumerate(
        ranking,
        start=1,
    ):
        data["rank"] = rank

    # ---------------------------------------------------------------
    # STEP 4:
    # Select two parents using the existing coverage strategy.
    # ---------------------------------------------------------------

    selection = select_parents(
        per_candidate
    )

    report = {
        "domain": paths.name,
        "round": round_number,
        "evaluation_method": "Fast Downward",
        "testcases_evaluated": [
            relative(path)
            for path in testcase_paths
        ],
        "ground_truth": expected,
        "models_evaluated": list(
            per_candidate.keys()
        ),
        "candidates": per_candidate,
        "selection": selection,
        "computed_at_utc": utc_now(),
    }

    save_json(
        _accuracy_file(
            paths,
            round_number,
        ),
        report,
    )

    return report


def select_parents(
    per_candidate: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Greedily choose two models by maximum unique testcase coverage.

    First choose the candidate with the highest accuracy.

    Then choose the candidate that contributes the largest
    number of additional correctly classified testcases.
    """

    labels = sorted(
        per_candidate.keys()
    )

    if not labels:
        raise RuntimeError(
            "No models were evaluated; cannot select parents."
        )

    def matched_set(
        label: str,
    ) -> set[str]:
        return set(
            per_candidate[label][
                "matched_testcases"
            ]
        )

    # ---------------------------------------------------------------
    # Parent 1:
    # Pick the candidate with the highest number of matches.
    # ---------------------------------------------------------------

    def consistency(label: str) -> float:
        return per_candidate[label].get("belief_consistency", 0.0)

    first = max(
        labels,
        key=lambda label: (
            per_candidate[label][
                "match_count"
            ],
            consistency(label),
            label,
        ),
    )

    covered = matched_set(first)

    remaining = [
        label
        for label in labels
        if label != first
    ]

    # ---------------------------------------------------------------
    # Parent 2:
    # Pick the candidate that contributes the most NEW matches.
    # ---------------------------------------------------------------

    if remaining:
        second = max(
            remaining,
            key=lambda label: (
                len(
                    matched_set(label)
                    - covered
                ),
                per_candidate[label][
                    "match_count"
                ],
                consistency(label),
                label,
            ),
        )

        second_gain = len(
            matched_set(second)
            - covered
        )

    else:
        second = first
        second_gain = 0

    combined = (
        covered
        | matched_set(second)
    )

    return {
        "chosen": [
            first,
            second,
        ],
        "reason": (
            f"{first} matched "
            f"{per_candidate[first]['match_count']} "
            "test case(s); "
            f"{second} adds {second_gain} "
            "unique match(es) not already "
            f"covered by {first}."
        ),
        "combined_matched_testcases": sorted(
            combined
        ),
        "combined_match_count": len(
            combined
        ),
    }