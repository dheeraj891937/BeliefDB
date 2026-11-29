"""Round orchestration and retry/checkpoint logic."""

from __future__ import annotations

from typing import Any

import config
from accuracy import evaluate_round
from gemini_client import generate_candidates
from json_utils import save_json, utc_now
from pddl_validation import (
    extract_required_predicates_from_files,
    extract_required_types_from_files,
    validate_candidate_batch,
)
from prompt import generation_user_prompt
from storage import append_dialogue, list_testcase_files, parent_file, relative, save_round


def generate_and_store_round(
    *,
    client: Any,
    paths: config.DomainPaths,
    round_number: int,
    description: str,
    parent_models: list[tuple[str, str]],
    user_feedback: str = "",
    grounded_context: dict[str, Any] | None = None,
    conversation_history: str = "",
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Generate six new candidates, preserve two parents, then evaluate all eight."""
    validation_feedback: list[str] = []
    attempts: list[dict[str, Any]] = []
    accepted_candidates: list[dict[str, str]] | None = None
    accepted_checks: list[dict[str, object]] = []

    required_predicates = extract_required_predicates_from_files(
        path.read_text(encoding="utf-8") for path in list_testcase_files(paths)
    )
    required_types = extract_required_types_from_files(
        path.read_text(encoding="utf-8") for path in list_testcase_files(paths)
    )

    if round_number == 1 and parent_models:
        raise ValueError("Round 1 cannot have parent models.")
    if round_number > 1 and len(parent_models) != config.PARENTS_PER_ROUND:
        raise ValueError(f"Round {round_number} requires exactly {config.PARENTS_PER_ROUND} preserved parents.")

    for attempt in range(1, config.GENERATION_ATTEMPTS + 1):
        print(f"Generation attempt {attempt}/{config.GENERATION_ATTEMPTS}...")
        user_prompt = generation_user_prompt(
            round_number=round_number,
            description=description,
            parent_models=parent_models,
            validation_feedback=validation_feedback,
            user_feedback=user_feedback,
            required_predicates=required_predicates,
            grounded_context=grounded_context,
            conversation_history=conversation_history,
        )
        raw_candidates, api_metadata = generate_candidates(client, user_prompt)
        normalized, checks, validation_feedback = validate_candidate_batch(
            raw_candidates, config.CANDIDATE_LABELS, required_predicates, required_types
        )
        attempt_record = {
            "attempt": attempt,
            "timestamp_utc": utc_now(),
            "api": api_metadata,
            "validation_feedback": validation_feedback,
            "candidate_checks": [check.to_dict() for check in checks],
            # Rejected batches are otherwise lost; keep their text for diagnosis.
            "rejected_candidates": raw_candidates if validation_feedback else None,
        }
        attempts.append(attempt_record)
        save_json(paths.log_dir / f"Round{round_number}_attempt{attempt}.json", attempt_record)

        if not validation_feedback:
            accepted_candidates = normalized
            accepted_checks = [check.to_dict() for check in checks]
            break

        print("The returned batch failed local checks; retrying with correction feedback.")
        for problem in validation_feedback:
            print(f"  - {problem}")

    if accepted_candidates is None:
        raise RuntimeError(
            f"Gemini did not produce a locally valid {len(config.CANDIDATE_LABELS)}-domain batch "
            f"after {config.GENERATION_ATTEMPTS} attempts for domain '{paths.name}'. See "
            f"LOGS/Round{round_number}_attempt*.json under Domains/{paths.name}/. "
            "Last validation errors: " + " | ".join(validation_feedback)
        )

    # P1/P2 are preserved exactly; C1-C6 are the six newly generated models.
    evaluation_models = [
        {"label": label, "pddl_domain": domain, "description": "Preserved parent model."}
        for label, domain in parent_models
    ] + accepted_candidates

    round_input = {
        "round": round_number,
        "domain": paths.name,
        "mode": "initial_generation" if round_number == 1 else "two_preserved_parents_plus_six_new_candidates",
        "domain_description_file": paths.description_file.name,
        "domain_description": description,
        "user_feedback": user_feedback or "",
        "grounded_context": grounded_context,
        "conversation_history": conversation_history,
        "required_predicates": required_predicates,
        "preserved_parents": [
            {"label": label, "file": relative(parent_file(paths, round_number, index))}
            for index, (label, _) in enumerate(parent_models, start=1)
        ],
        "new_candidates": list(config.CANDIDATE_LABELS),
        "created_at_utc": utc_now(),
    }
    metadata = {
        "round": round_number,
        "domain": paths.name,
        "status": "complete",
        "model": config.MODEL_NAME,
        "attempt_count": len(attempts),
        "attempts": attempts,
        "accepted_candidate_checks": accepted_checks,
        "preserved_parent_labels": [label for label, _ in parent_models],
        "evaluation_model_labels": [item["label"] for item in evaluation_models],
        "formal_pddl_validation_performed": False,
        "grounded_context_used": grounded_context is not None,
        "completed_at_utc": utc_now(),
    }

    # Candidate files must be on disk before accuracy evaluation reads them.
    save_round(
        paths=paths,
        round_number=round_number,
        candidates=accepted_candidates,
        parent_models=parent_models,
        round_input=round_input,
        generation_metadata=metadata,
    )

    try:
        print(f"\nComputing accuracy for Round {round_number}: evaluating {len(evaluation_models)} models...")
        accuracy_report = evaluate_round(
            paths=paths,
            round_number=round_number,
            candidates=evaluation_models,
        )
        metadata["accuracy"] = accuracy_report
        metadata["accuracy_error"] = None
    except Exception as exc:
        print(f"Accuracy evaluation failed: {exc}")
        metadata["accuracy"] = None
        metadata["accuracy_error"] = str(exc)

    output_dir = save_round(
        paths=paths,
        round_number=round_number,
        candidates=accepted_candidates,
        parent_models=parent_models,
        round_input=round_input,
        generation_metadata=metadata,
    )

    append_dialogue(
        paths,
        {
            "round": round_number,
            "domain": paths.name,
            "timestamp_utc": utc_now(),
            "input_mode": "description_only" if round_number == 1 else "two_preserved_parents_plus_six_new_candidates",
            "parent_files": round_input["preserved_parents"],
            "output_directory": relative(output_dir),
            "beliefdb": {
                "grounded_context_used": grounded_context is not None,
                "open_divergences_count": len((grounded_context or {}).get("openDivergences") or []),
            },
        },
    )
    return accepted_candidates, metadata
