"""Project configuration loaded from environment variables, plus per-domain paths.

This project supports multiple independent domains at once. Each domain gets
its own folder under Domains/<name>/ with its own description, rounds,
ground-truth model, test cases, and logs. Nothing here is shared across
domains except the global Gemini/Vertex AI settings below.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DOMAINS_DIR = ROOT / "Domains"

# Fast Downward planner used for objective PDDL evaluation.
# By default, it expects the planner to be cloned into:
# <project-root>/downward/
FAST_DOWNWARD_PATH = Path(
    os.getenv(
        "FAST_DOWNWARD_PATH",
        str(ROOT / "downward" / "fast-downward.py"),
    )
)

# Maximum time allowed for Fast Downward on one testcase.
PLANNER_TIMEOUT = int(os.getenv("PLANNER_TIMEOUT", "60"))
# Fast Downward runs executed in parallel (each in its own temporary directory).
PLANNER_WORKERS = max(1, int(os.getenv("PLANNER_WORKERS", str(os.cpu_count() or 4))))

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_OUTPUT_TOKENS = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "40000"))
# Per-request timeout for Gemini calls (seconds); generation normally takes about a minute.
GEMINI_REQUEST_TIMEOUT_S = int(os.getenv("GEMINI_REQUEST_TIMEOUT_S", "300"))
# Gemini is called through Vertex AI with Application Default Credentials.
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
# "global": gemini-3.x models are not served from regional endpoints such as
# us-central1 (verified 2026-10-18: 404 there, OK on global).
GOOGLE_CLOUD_LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "global").strip()
GENERATION_ATTEMPTS = int(os.getenv("GENERATION_ATTEMPTS", "3"))
ACCURACY_ATTEMPTS = int(os.getenv("ACCURACY_ATTEMPTS", "3"))
CANDIDATE_LABELS = tuple(f"C{i}" for i in range(1, 7))
PARENTS_PER_ROUND = 2

# BeliefDB grounding integration (optional). BELIEFDB_ENABLED=false runs pddlgen
# exactly as it did before this integration, with no network dependency.
BELIEFDB_BASE_URL = os.getenv("BELIEFDB_BASE_URL", "http://localhost:8080").strip()
BELIEFDB_REQUEST_TIMEOUT = int(os.getenv("BELIEFDB_REQUEST_TIMEOUT", "30"))
BELIEFDB_ENABLED = os.getenv("BELIEFDB_ENABLED", "true").strip().lower() != "false"
# Auth for a security-enabled BeliefDB: a ready JWT, or a subject to mint a dev token for.
BELIEFDB_TOKEN = os.getenv("BELIEFDB_TOKEN", "").strip()
BELIEFDB_DEV_TOKEN_SUBJECT = os.getenv("BELIEFDB_DEV_TOKEN_SUBJECT", "").strip()
# Confidence stamped on AGENT_WORLD beliefs derived from the selected model's PDDL.
# Kept constant so each round's snapshot supersedes the previous one under
# BeliefDB's weighted revision strategy (incoming >= existing confidence).
BELIEFDB_AGENT_CONFIDENCE = float(os.getenv("BELIEFDB_AGENT_CONFIDENCE", "0.9"))
# Human interruptions per round; unasked acts stay pending and are asked next round.
BELIEFDB_MAX_QUESTIONS_PER_ROUND = int(os.getenv("BELIEFDB_MAX_QUESTIONS_PER_ROUND", "3"))

# BeliefDB v2 improvements. Every switch off = the v1 behaviour that produced the earlier results.
# Experiments toggle these per condition; see belief_v2.py.
BELIEFDB_V2_HYBRID = False      # raw-text fallback for relevant statements that yield no belief
BELIEFDB_V2_SCOPE = False       # scope classification: statements about other systems never become beliefs
BELIEFDB_V2_VAGUE = False       # ask what a vague statement means (once a model exists)
BELIEFDB_V2_VERIFY = False      # verify unverified beliefs the model has already adopted
BELIEFDB_V2_REVISION = False    # a confirmation supersedes a contradicting belief
BELIEFDB_V2_CALIBRATE = False   # frozen, evidence-category confidence values
BELIEFDB_V2_SELECT = False      # break ties in parent selection by agreement with the user's beliefs
BELIEFDB_V2_FLAGS = ("HYBRID", "SCOPE", "VAGUE", "VERIFY", "REVISION", "CALIBRATE", "SELECT")
# Exploratory mechanism control only (not part of v2): "newest" breaks selection ties in favour of newly
# generated candidates without using any beliefs. None keeps the original tie-break.
SELECTION_TIEBREAK_MODE = None

# Every generated domain may declare only this subset of PDDL requirements.
ALLOWED_REQUIREMENTS = (":strips", ":typing", ":negative-preconditions")

_SLUG_RE = re.compile(r"[^a-z0-9_-]+")


def slugify_domain_name(name: str) -> str:
    """Turn a user-typed domain name into a safe, stable folder name."""
    slug = _SLUG_RE.sub("-", name.strip().lower()).strip("-")
    if not slug:
        raise ValueError("The domain name must contain at least one letter or digit.")
    return slug


@dataclass(frozen=True)
class DomainPaths:
    """All file locations for a single domain, rooted at Domains/<name>/."""

    name: str
    root: Path

    @property
    def pddl_dir(self) -> Path:
        return self.root / "PDDL"

    @property
    def plan_dir(self) -> Path:
        return self.root / "PLAN"

    @property
    def testcase_dir(self) -> Path:
        return self.root / "Testcase"

    @property
    def log_dir(self) -> Path:
        return self.root / "LOGS"

    @property
    def description_file(self) -> Path:
        return self.root / "description.txt"

    @property
    def project_file(self) -> Path:
        return self.root / "project_data.json"

    @property
    def dialogue_file(self) -> Path:
        return self.log_dir / "dialogue.json"

    @property
    def true_model_file(self) -> Path:
        return self.pddl_dir / "True_model.domain.pddl"

    @property
    def true_model_results_file(self) -> Path:
        return self.testcase_dir / "true_model_test_results.json"

    def ensure_directories(self) -> None:
        for path in (self.pddl_dir, self.plan_dir, self.testcase_dir, self.log_dir):
            path.mkdir(parents=True, exist_ok=True)


def for_domain(name: str) -> DomainPaths:
    slug = slugify_domain_name(name)
    return DomainPaths(name=slug, root=DOMAINS_DIR / slug)


def list_domains() -> list[str]:
    """Names of every domain that has at least started a project (has project_data.json)."""
    if not DOMAINS_DIR.exists():
        return []
    return sorted(
        path.name
        for path in DOMAINS_DIR.iterdir()
        if path.is_dir() and (path / "project_data.json").exists()
    )


def ensure_directories() -> None:
    DOMAINS_DIR.mkdir(parents=True, exist_ok=True)