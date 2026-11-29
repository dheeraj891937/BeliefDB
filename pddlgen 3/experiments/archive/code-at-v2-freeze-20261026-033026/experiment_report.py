"""Shared helpers for experiment scripts: quiet terminal output and the human-readable
experiment_summary.md.

* quiet(log_file): sends everything the pipeline prints (planner progress, Gemini wait
  messages, simulated-human dialogue) to a per-run detail log instead of the terminal.
* say(...): one concise progress line on the real terminal (also safe inside quiet()).
* The summary helpers render measured numbers only; interpretation is phrased from
  those numbers and labelled as such -- an improvement is reported only when a
  measured difference exists, together with the number of runs behind it.
"""

from __future__ import annotations

import contextlib
import statistics
import sys
import warnings
from pathlib import Path
from typing import Any, Iterator

warnings.filterwarnings("ignore", category=DeprecationWarning)


def say(message: str) -> None:
    print(message, file=sys.__stdout__, flush=True)


@contextlib.contextmanager
def quiet(log_file: Path) -> Iterator[None]:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as handle:
        with contextlib.redirect_stdout(handle), contextlib.redirect_stderr(handle):
            yield


def mean(values: list[float]) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.mean(values), 3) if values else None


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def pct(value: float | None) -> str:
    return "—" if value is None else f"{100 * value:.0f}%"


def table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(fmt(cell) for cell in row) + " |" for row in rows]
    return lines


def compare(baseline: float | None, beliefdb: float | None, n_runs: int, *, higher_is_better: bool = True) -> str:
    """One measured, hedged sentence comparing the two conditions."""
    if baseline is None or beliefdb is None:
        return "not measured yet (a condition has no completed rounds)."
    delta = beliefdb - baseline if higher_is_better else baseline - beliefdb
    runs = f"{n_runs} run{'s' if n_runs != 1 else ''} per condition"
    if abs(delta) < 1e-9:
        return f"no measured difference ({fmt(baseline)} vs {fmt(beliefdb)}; {runs})."
    direction = "better" if delta > 0 else "worse"
    caution = " Too few runs to call this reliable." if n_runs < 3 else ""
    return f"BeliefDB measured {direction} by {fmt(abs(delta))} ({fmt(baseline)} → {fmt(beliefdb)}; {runs}).{caution}"


def write_atomic(path: Path, text: str) -> None:
    import os
    import threading

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
