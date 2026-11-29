"""Synchronize per-round index files and true-model result trackers for every domain."""

from __future__ import annotations

from pathlib import Path

from env_utils import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

import config  # noqa: E402
from storage import (  # noqa: E402
    create_or_sync_plan_template,
    create_or_sync_true_model_results,
    load_project,
)


def sync_domain(name: str) -> None:
    paths = config.for_domain(name)
    project = load_project(paths)
    latest = int(project.get("latest_completed_round", 0)) if project else 0
    for round_number in range(1, latest + 1):
        print(create_or_sync_plan_template(paths, round_number))
    print(create_or_sync_true_model_results(paths))


def main() -> None:
    config.ensure_directories()
    domains = config.list_domains()
    if not domains:
        print("No domains found under Domains/. Run python main.py first.")
        return
    for name in domains:
        print(f"--- {name} ---")
        sync_domain(name)


if __name__ == "__main__":
    main()