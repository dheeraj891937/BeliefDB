"""Gemini on Vertex AI: PDDL generation and evaluation calls."""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Any, Callable, TypeVar

from google import genai
from google.genai import types

import config
from prompt import ACCURACY_SYSTEM_PROMPT, SYSTEM_PROMPT

T = TypeVar("T")


def make_client() -> genai.Client:
    """Create a Gemini client on Vertex AI, authenticated with Application Default
    Credentials (run `gcloud auth application-default login` once). No API key is
    used: project and location are passed explicitly, so the SDK never falls back
    to the Gemini Developer API."""
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT", config.GOOGLE_CLOUD_PROJECT).strip()
    location = os.getenv("GOOGLE_CLOUD_LOCATION", config.GOOGLE_CLOUD_LOCATION).strip()
    if not project_id:
        raise RuntimeError(
            "GOOGLE_CLOUD_PROJECT is not set. Set it in .env to your GCP project ID "
            "(gcloud config get-value project)."
        )
    if not location:
        raise RuntimeError("GOOGLE_CLOUD_LOCATION is empty. Set it in .env (e.g. global).")
    # A request timeout, so a connection that drops mid-call fails (and can be
    # retried) instead of hanging forever.
    return genai.Client(
        vertexai=True,
        project=project_id,
        location=location,
        credentials=_shared_credentials(),
        http_options=types.HttpOptions(timeout=config.GEMINI_REQUEST_TIMEOUT_S * 1000),
    )


_CREDENTIALS = None


def _shared_credentials():
    """One Application Default Credentials object for the whole process. Every client
    otherwise loads its own and fetches a fresh access token (an extra network round
    trip to oauth2.googleapis.com per call); shared credentials refresh only when the
    token expires (about hourly)."""
    global _CREDENTIALS
    if _CREDENTIALS is None:
        import google.auth

        _CREDENTIALS, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return _CREDENTIALS


def candidate_schema() -> dict[str, Any]:
    """Structured response schema for six newly generated candidates."""
    count = len(config.CANDIDATE_LABELS)
    return {
        "type": "object",
        "properties": {
            "candidates": {
                "type": "array",
                "minItems": count,
                "maxItems": count,
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string", "enum": list(config.CANDIDATE_LABELS)},
                        "pddl_domain": {"type": "string"},
                        "description": {"type": "string"},
                    },
                    "required": ["label", "pddl_domain", "description"],
                },
            }
        },
        "required": ["candidates"],
    }


def accuracy_schema(expected_count: int) -> dict[str, Any]:
    """Structured response schema for every testcase of one model."""
    return {
        "type": "object",
        "properties": {
            "results": {
                "type": "array",
                "minItems": expected_count,
                "maxItems": expected_count,
                "items": {
                    "type": "object",
                    "properties": {
                        "problem_file": {"type": "string"},
                        "candidate_solvable": {"type": "boolean"},
                        "candidate_plan": {"type": "array", "items": {"type": "string"}},
                        "matches_ground_truth": {"type": "boolean"},
                        "reasoning": {"type": "string"},
                    },
                    "required": [
                        "problem_file", "candidate_solvable", "candidate_plan",
                        "matches_ground_truth", "reasoning",
                    ],
                },
            }
        },
        "required": ["results"],
    }


TRANSIENT_CODES = {429, 500, 503, 504}
RETRY_DELAYS_SECONDS = (15, 30, 60, 120, 180)


def _retry_transient(action: Callable[[], T]) -> T:
    """Retry overload / rate-limit errors with a growing wait; any other error is raised at once."""
    for attempt, delay in enumerate(RETRY_DELAYS_SECONDS, start=1):
        try:
            return action()
        except Exception as exc:
            if getattr(exc, "code", None) not in TRANSIENT_CODES:
                raise
            print(
                f"\nGemini is busy (HTTP {exc.code}); waiting {delay}s before retry "
                f"{attempt}/{len(RETRY_DELAYS_SECONDS)}...",
                flush=True,
            )
            time.sleep(delay)
    return action()


# Cumulative Gemini usage of this process, per purpose ("doing"): calls and tokens.
# Experiments snapshot it around each round to report cost; nothing else reads it.
USAGE: dict[str, dict[str, int]] = {}


def _record_usage(doing: str, response: Any) -> None:
    usage = getattr(response, "usage_metadata", None)
    entry = USAGE.setdefault(doing, {"calls": 0, "prompt_tokens": 0, "output_tokens": 0, "thinking_tokens": 0})
    entry["calls"] += 1
    entry["prompt_tokens"] += getattr(usage, "prompt_token_count", None) or 0
    entry["output_tokens"] += getattr(usage, "candidates_token_count", None) or 0
    entry["thinking_tokens"] += getattr(usage, "thoughts_token_count", None) or 0


def with_wait_messages(action: Callable[[], T], *, doing: str) -> T:
    """Print periodic status during long Vertex AI calls."""
    finished = threading.Event()

    def reporter() -> None:
        elapsed = 0
        while not finished.wait(10):
            elapsed += 10
            print(f"Gemini is still {doing}... {elapsed} seconds elapsed.", flush=True)

    thread = threading.Thread(target=reporter, daemon=True)
    thread.start()
    try:
        response = _retry_transient(action)
        _record_usage(doing, response)
        return response
    finally:
        finished.set()
        thread.join(timeout=1)


def parse_json_response(response: Any) -> dict[str, Any]:
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError("Gemini returned an empty response.")
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Gemini returned invalid JSON:\n{text}") from exc
    if not isinstance(value, dict):
        raise RuntimeError("Gemini returned a JSON value that is not an object.")
    return value


def metadata_from_response(response: Any) -> dict[str, Any]:
    usage = getattr(response, "usage_metadata", None)
    return {
        "model": config.MODEL_NAME,
        "finish_reason": getattr(response, "finish_reason", None),
        "usage": {
            "prompt_token_count": getattr(usage, "prompt_token_count", None),
            "candidates_token_count": getattr(usage, "candidates_token_count", None),
            "total_token_count": getattr(usage, "total_token_count", None),
        },
    }


def generate_candidates(client: genai.Client, user_prompt: str) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Generate six PDDL candidates plus a plain-language explanation for each."""
    def request() -> Any:
        return client.models.generate_content(
            model=config.MODEL_NAME,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=1.0,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=candidate_schema(),
            ),
        )

    response = with_wait_messages(request, doing=f"generating the {len(config.CANDIDATE_LABELS)} domains")
    print(f"Gemini response received. Checking the {len(config.CANDIDATE_LABELS)} domains...", flush=True)
    payload = parse_json_response(response)
    candidates = payload.get("candidates", [])
    if not isinstance(candidates, list):
        raise RuntimeError("Gemini returned a non-list candidates field.")
    return candidates, metadata_from_response(response)


def evaluate_candidate_accuracy(
    client: genai.Client, user_prompt: str, expected_count: int
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Plan and cross-validate one model against every testcase."""
    def request() -> Any:
        return client.models.generate_content(
            model=config.MODEL_NAME,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=ACCURACY_SYSTEM_PROMPT,
                temperature=0.0,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
                response_schema=accuracy_schema(expected_count),
            ),
        )

    response = with_wait_messages(request, doing="planning and cross-validating against the ground truth")
    payload = parse_json_response(response)
    results = payload.get("results", [])
    if not isinstance(results, list):
        raise RuntimeError("Gemini returned a non-list results field.")
    return results, metadata_from_response(response)
