"""Write path for the log. Standard library only, on purpose.

This runs while a drill is in progress. A dependency resolve failure or a
validation exception here would cost a session, so the writer stays
stdlib json and appends line by line. Schema enforcement lives in
``quantdrill.schema`` and runs on read, in ``quantdrill.analyze``.

Two files at two grains:
  attempts.jsonl  one row per item — the grain everything is derived from
  sessions.jsonl  one row per sitting — summary counts, stored not derived
"""

from __future__ import annotations

import json
import os
from pathlib import Path

HOME = Path(os.environ.get("QUANTDRILL_HOME", Path.home() / ".quantdrill"))
ATTEMPTS = HOME / "attempts.jsonl"
SESSIONS = HOME / "sessions.jsonl"


def _append(path: Path, rows: list[dict[str, object]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path


def write_session(
    summary: dict[str, object], attempts: list[dict[str, object]]
) -> Path:
    """Append one session summary and its per-attempt rows."""
    _append(ATTEMPTS, attempts)
    _append(SESSIONS, [summary])
    return HOME


def read_lines(path: Path) -> list[dict[str, object]]:
    """Raw jsonl read with per-line tolerance. Validation is the caller's job."""
    if not path.exists():
        return []
    out: list[dict[str, object]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _num(row: dict[str, object], key: str) -> float:
    """Narrow one logged field to a number. quick_log is deliberately
    dependency-free, so it cannot use the pydantic models in schema.py."""
    v = row.get(key)
    return float(v) if isinstance(v, (int, float)) else 0.0


def quick_log(last: int = 15, drill: str | None = None) -> None:
    """Dependency-free score history. `quantdrill stats` is the polars view."""
    rows = read_lines(SESSIONS)
    if drill:
        rows = [r for r in rows if r.get("drill") == drill]
    if not rows:
        print(f"No sessions logged yet ({SESSIONS}).")
        return
    print(
        f"\n  {'when':<17} {'drill':<13} {'score':>6} {'ok':>4} {'wr':>4} "
        f"{'sk':>4} {'un':>4} {'acc':>5}"
    )
    for r in rows[-last:]:
        att = _num(r, "correct") + _num(r, "wrong")
        acc = f"{_num(r, 'correct') / att:.0%}" if att else "  --"
        print(
            f"  {str(r['started'])[:16]:<17} {r['drill']!s:<13} "
            f"{_num(r, 'score'):>+6.2f} {_num(r, 'correct'):>4.0f} "
            f"{_num(r, 'wrong'):>4.0f} {_num(r, 'skipped'):>4.0f} "
            f"{_num(r, 'unseen'):>4.0f} {acc:>5}"
        )
