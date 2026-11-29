"""Small terminal input helpers shared across main.py and clarification.py.

Split out from main.py so clarification.py can reuse read_multiline without a
circular import (main.py imports clarification.py to run the clarification loop).
"""

from __future__ import annotations


def read_multiline(title: str, *, required: bool = True) -> str:
    print(f"\n{title}")
    print("Paste multiple lines. Enter a line containing only END when finished.")
    lines: list[str] = []
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt):
            print("\nInput cancelled.")
            return ""
        if line.strip() == "END":
            break
        lines.append(line)

    value = "\n".join(lines).strip()
    if required and not value:
        print("This input cannot be empty.")
        return read_multiline(title, required=required)
    return value


def ask_yes_no(prompt: str, *, default: bool) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        try:
            answer = input(f"{prompt} {suffix}: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nStopped.")
            return False
        if not answer:
            return default
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        print("Enter y or n.")
