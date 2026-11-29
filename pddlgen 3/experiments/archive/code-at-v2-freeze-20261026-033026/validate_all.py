"""Run the project's lightweight local checks over every generated domain file,
across all domains under Domains/."""

from __future__ import annotations

import sys
from pathlib import Path

from pddl_validation import check_domain

ROOT = Path(__file__).resolve().parent


def main() -> int:
    files = sorted((ROOT / "Domains").glob("*/PDDL/Round*/C*.domain.pddl"))
    if not files:
        print("No generated candidate files found under Domains/.")
        return 0

    failures = 0
    for path in files:
        check = check_domain(path.stem.split(".", 1)[0], path.read_text(encoding="utf-8"))
        status = "PASS" if check.valid else "FAIL"
        print(f"{status}: {path.relative_to(ROOT)} | domain={check.domain_name}")
        for error in check.errors:
            print(f"  error: {error}")
        for warning in check.warnings:
            print(f"  warning: {warning}")
        failures += 0 if check.valid else 1

    domain_count = len({path.relative_to(ROOT).parts[1] for path in files})
    print(f"Checked {len(files)} files across {domain_count} domain(s); failures: {failures}")
    print("Note: these are structural checks, not formal VAL validation.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())