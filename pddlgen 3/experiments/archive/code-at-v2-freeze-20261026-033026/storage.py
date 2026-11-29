"""Persistent project, round, testcase, and manual-plan storage.

Every function here operates within one domain, identified by a
config.DomainPaths instance passed in by the caller (see config.for_domain).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import config
from json_utils import load_json, save_json, utc_now


def round_directory(paths: config.DomainPaths, round_number: int) -> Path:
    return paths.pddl_dir / f"Round{round_number}"


def plan_file(paths: config.DomainPaths, round_number: int) -> Path:
    return paths.plan_dir / f"Round{round_number}.json"


def candidate_file(paths: config.DomainPaths, round_number: int, label: str) -> Path:
    return round_directory(paths, round_number) / f"{label}.domain.pddl"


def parent_file(paths: config.DomainPaths, round_number: int, parent_number: int) -> Path:
    return round_directory(paths, round_number) / f"Parent{parent_number}.domain.pddl"


def model_description_file(paths: config.DomainPaths, round_number: int, label: str) -> Path:
    return round_directory(paths, round_number) / f"{label}.description.txt"


def load_project(paths: config.DomainPaths) -> dict[str, Any]:
    return load_json(paths.project_file, {})


def save_project(paths: config.DomainPaths, project: dict[str, Any]) -> None:
    project["updated_at_utc"] = utc_now()
    save_json(paths.project_file, project)


def initialize_project(paths: config.DomainPaths, description: str) -> dict[str, Any]:
    cleaned = description.strip()
    if not cleaned:
        raise ValueError("The domain description cannot be empty.")

    paths.ensure_directories()
    paths.description_file.write_text(cleaned + "\n", encoding="utf-8")
    project = {
        "project_version": 3,
        "domain_name": paths.name,
        "created_at_utc": utc_now(),
        "updated_at_utc": utc_now(),
        "description_file": paths.description_file.name,
        "latest_completed_round": 0,
        "rounds": [],
    }
    save_project(paths, project)
    return project


def load_description(paths: config.DomainPaths) -> str:
    if not paths.description_file.exists():
        return ""
    return paths.description_file.read_text(encoding="utf-8").strip()


def append_dialogue(paths: config.DomainPaths, entry: dict[str, Any]) -> None:
    dialogue = load_json(paths.dialogue_file, [])
    if not isinstance(dialogue, list):
        raise RuntimeError(f"{paths.dialogue_file} must contain a JSON array.")
    dialogue.append(entry)
    save_json(paths.dialogue_file, dialogue)


def list_testcase_files(paths: config.DomainPaths) -> list[Path]:
    # Use suffix.lower() so both .pddl and .PDDL testcase names are detected.
    return sorted(
        path
        for path in paths.testcase_dir.rglob("*")
        if path.is_file() and path.suffix.lower() == ".pddl"
    )


def relative(path: Path) -> str:
    return path.relative_to(config.ROOT).as_posix()


def save_round(
    *,
    paths: config.DomainPaths,
    round_number: int,
    candidates: list[dict[str, str]],
    parent_models: list[tuple[str, str]],
    round_input: dict[str, Any],
    generation_metadata: dict[str, Any],
) -> Path:
    output_dir = round_directory(paths, round_number)
    output_dir.mkdir(parents=True, exist_ok=True)

    for index, (label, domain) in enumerate(parent_models, start=1):
        parent_file(paths, round_number, index).write_text(domain.rstrip() + "\n", encoding="utf-8")
        model_description_file(paths, round_number, f"Parent{index}").write_text(
            f"Preserved parent ({label}).\n", encoding="utf-8"
        )

    for candidate in candidates:
        label = candidate["label"]
        candidate_file(paths, round_number, label).write_text(
            candidate["pddl_domain"].rstrip() + "\n", encoding="utf-8"
        )
        model_description_file(paths, round_number, label).write_text(
            str(candidate.get("description", "")).strip() + "\n", encoding="utf-8"
        )

    save_json(output_dir / "round_input.json", round_input)
    save_json(output_dir / "generation_metadata.json", generation_metadata)
    return output_dir


def load_round_candidates(paths: config.DomainPaths, round_number: int) -> dict[str, str]:
    result: dict[str, str] = {}
    for label in config.CANDIDATE_LABELS:
        path = candidate_file(paths, round_number, label)
        if path.exists():
            result[label] = path.read_text(encoding="utf-8")
    return result


def create_or_sync_plan_template(paths: config.DomainPaths, round_number: int) -> Path:
    """Create (or refresh) the light per-round index file.

    This file only tracks which domain file belongs to which candidate label and
    which test cases exist. It is not meant for manual editing: plan validity is
    computed automatically by the LLM at the end of the round (see accuracy.py)
    and written into LOGS/Round{N}_accuracy.json, not typed in here by hand.
    """
    path = plan_file(paths, round_number)
    existing = load_json(path, {})
    testcase_names = [relative(item) for item in list_testcase_files(paths)]

    if not existing:
        existing = {
            "round": round_number,
            "domain": paths.name,
            "note": (
                "Plan generation and ground-truth matching are computed automatically by "
                "the LLM at the end of the round. See LOGS/Round{round}_accuracy.json for "
                "results and the auto-selected next-round parents."
            ).format(round=round_number),
            "testcases_detected": testcase_names,
            "candidates": {},
            "updated_at_utc": utc_now(),
        }

    existing["testcases_detected"] = testcase_names
    candidates = existing.setdefault("candidates", {})
    # Six newly generated candidates.
    for label in config.CANDIDATE_LABELS:
        record = candidates.setdefault(label, {})
        record["domain_file"] = relative(candidate_file(paths, round_number, label))
        record["description_file"] = relative(model_description_file(paths, round_number, label))

    # Two preserved parents are part of the evaluated population from Round 2 onward.
    if round_number > 1:
        for index in range(1, config.PARENTS_PER_ROUND + 1):
            label = f"P{index}"
            record = candidates.setdefault(label, {})
            record["domain_file"] = relative(parent_file(paths, round_number, index))
            record["description_file"] = relative(model_description_file(paths, round_number, f"Parent{index}"))

    existing["evaluation_population"] = (
        [f"P{i}" for i in range(1, config.PARENTS_PER_ROUND + 1)]
        if round_number > 1 else []
    ) + list(config.CANDIDATE_LABELS)
    existing["accuracy_file"] = relative(paths.log_dir / f"Round{round_number}_accuracy.json")
    existing["updated_at_utc"] = utc_now()
    save_json(path, existing)
    return path


def create_or_sync_true_model_results(paths: config.DomainPaths) -> Path:
    path = paths.true_model_results_file
    existing = load_json(path, {})
    testcase_names = [relative(item) for item in list_testcase_files(paths)]
    if not existing:
        existing = {
            "true_model_file": relative(paths.true_model_file),
            "note": (
                "This file only tracks which test cases exist. Plan validity against this "
                "ground-truth model is computed automatically by the LLM at the end of each "
                "round (see accuracy.py and LOGS/Round{N}_accuracy.json) and is not entered "
                "here by hand."
            ),
            "testcases": [],
        }
    existing["testcases"] = testcase_names
    existing["updated_at_utc"] = utc_now()
    save_json(path, existing)
    return path