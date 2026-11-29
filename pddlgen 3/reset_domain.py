"""Reset a domain, either its round history only or everything.

Two reset levels:
1. Rounds only -- deletes project_data.json, description.txt, every Round*
   folder/file, and the round-by-round logs, but KEEPS PDDL/True_model.domain.pddl
   and Testcase/, so you don't have to re-paste the ground truth or re-add test
   cases. Running python main.py afterward treats the domain as brand new:
   it asks for a fresh description and starts again at Round 1.
2. Full reset -- deletes Domains/<name>/ entirely, including the ground-truth
   model and test cases.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from env_utils import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

import config  # noqa: E402


def choose_domain() -> config.DomainPaths | None:
    domains = config.list_domains()
    if not domains:
        print("No domains found under Domains/.")
        return None
    print("\nDomains:")
    for index, name in enumerate(domains, start=1):
        print(f"  {index}. {name}")
    while True:
        try:
            choice = input(f"Choose a domain to reset [1-{len(domains)}] (blank to cancel): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return None
        if not choice:
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(domains):
            return config.for_domain(domains[int(choice) - 1])
        print("Enter a valid number.")


def reset_rounds_only(paths: config.DomainPaths) -> None:
    """Delete round history and saved description/project state, but keep the
    ground-truth model and test cases so they don't need to be re-entered."""
    if paths.project_file.exists():
        paths.project_file.unlink()
    if paths.description_file.exists():
        paths.description_file.unlink()
    if paths.pddl_dir.exists():
        for round_dir in paths.pddl_dir.glob("Round*"):
            shutil.rmtree(round_dir)
    if paths.plan_dir.exists():
        for plan_file in paths.plan_dir.glob("Round*.json"):
            plan_file.unlink()
    if paths.log_dir.exists():
        for log_file in paths.log_dir.glob("Round*_*.json"):
            log_file.unlink()
        if paths.dialogue_file.exists():
            paths.dialogue_file.unlink()
    print(f"\nReset round history for '{paths.name}'.")
    print("Kept: PDDL/True_model.domain.pddl and everything under Testcase/.")
    print("Run python main.py and choose this domain to describe it again and start at Round 1.")


def reset_fully(paths: config.DomainPaths) -> None:
    shutil.rmtree(paths.root)
    print(f"\nDeleted Domains/{paths.name}/ entirely, including its ground-truth model and test cases.")


def main() -> None:
    config.ensure_directories()
    paths = choose_domain()
    if paths is None:
        print("Nothing to reset.")
        return

    print(f"\nDomain '{paths.name}' selected.")
    print("1. Reset round history only (keeps True_model.domain.pddl and Testcase/)")
    print("2. Full reset (deletes everything for this domain, including test cases)")
    try:
        choice = input("Choose 1 or 2 (blank to cancel): ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return
    if choice not in {"1", "2"}:
        print("Cancelled.")
        return

    try:
        confirm_name = input(f"Type '{paths.name}' to confirm: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return
    if confirm_name != paths.name:
        print("Name did not match; cancelled.")
        return

    if choice == "1":
        reset_rounds_only(paths)
    else:
        reset_fully(paths)


if __name__ == "__main__":
    main()