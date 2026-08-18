"""Timed session loop, scoring, and the post-session report."""

from __future__ import annotations

import random
import statistics
import time
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from .items import CORRECT, SKIP, WRONG, Item, ParseError, expected_text, grade

# (generator, weight) pairs. Weight sets how often a family is drawn, so
# the mix can be retuned without touching the generators themselves.
Bank = Sequence[tuple[Callable[[random.Random], Item], int]]


@dataclass
class Attempt:
    family: str
    prompt: str
    answer: str
    given: str
    verdict: str
    seconds: float
    # Float because Intervals scores continuously (lower/upper on a hit).
    # Every other kind uses +1 / -1 / 0.
    points: float = 0.0


@dataclass
class Session:
    drill: str
    minutes: float
    planned: int
    seed: int
    started: str
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    elapsed: float = 0.0
    attempts: list[Attempt] = field(default_factory=list)

    # --- scoring -------------------------------------------------------
    @property
    def n_correct(self) -> int:
        return sum(a.verdict == CORRECT for a in self.attempts)

    @property
    def n_wrong(self) -> int:
        return sum(a.verdict == WRONG for a in self.attempts)

    @property
    def n_skip(self) -> int:
        return sum(a.verdict == SKIP for a in self.attempts)

    @property
    def n_unseen(self) -> int:
        return max(0, self.planned - len(self.attempts))

    @property
    def score(self) -> float:
        """Sum of per-item points: +1 correct, -1 wrong, 0 skipped or never
        reached — except Intervals, where a hit is worth lower/upper."""
        return sum(a.points for a in self.attempts)

    @property
    def attempted(self) -> int:
        return self.n_correct + self.n_wrong

    @property
    def accuracy(self) -> float | None:
        return self.n_correct / self.attempted if self.attempted else None

    # --- persistence -----------------------------------------------------
    def to_summary(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "drill": self.drill,
            "started": self.started,
            "minutes": self.minutes,
            "seed": self.seed,
            "planned": self.planned,
            "elapsed": round(self.elapsed, 2),
            "score": round(self.score, 4),
            "correct": self.n_correct,
            "wrong": self.n_wrong,
            "skipped": self.n_skip,
            "unseen": self.n_unseen,
        }

    def to_attempt_rows(self) -> list[dict[str, object]]:
        return [
            {
                "session_id": self.session_id,
                "started": self.started,
                "drill": self.drill,
                "idx": i,
                "family": a.family,
                "prompt": a.prompt,
                "answer": a.answer,
                "given": a.given,
                "verdict": a.verdict,
                "seconds": round(a.seconds, 3),
                "points": round(a.points, 4),
            }
            for i, a in enumerate(self.attempts, 1)
        ]


def _mmss(seconds: float) -> str:
    seconds = max(0.0, seconds)
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def _pts(x: float) -> str:
    """Integers stay integers; only Intervals produces fractional points."""
    return f"{x:+.0f}" if abs(x - round(x)) < 1e-9 else f"{x:+.2f}"


def _hint(item: Item) -> str:
    """What a valid input looks like, per item kind."""
    return {
        "choice": "a single letter",
        "rank": "an ordering like BAC",
        "interval": "two numbers: lower upper",
    }.get(item.kind, "a number or fraction")


def build_items(families: Bank, count: int, rng: random.Random) -> list[Item]:
    """Weighted sample without letting one family clump at the front."""
    pool: list[Callable[[random.Random], Item]] = []
    for gen, weight in families:
        pool.extend([gen] * weight)
    items: list[Item] = []
    last = None
    while len(items) < count:
        gen = rng.choice(pool)
        if gen is last and len(pool) > 1 and rng.random() < 0.7:
            continue
        last = gen
        items.append(gen(rng))
    return items


def run(
    drill: str,
    items: list[Item],
    minutes: float,
    seed: int,
    banner: str = "",
    per_item_sec: float | None = None,
) -> Session:
    session = Session(
        drill=drill,
        minutes=minutes,
        planned=len(items),
        seed=seed,
        started=datetime.now(UTC).isoformat(timespec="seconds"),
    )

    print()
    print("=" * 64)
    print(f"  {drill}   {len(items)} items   {minutes:g} min   seed {seed}")
    if banner:
        print(f"  {banner}")
    if per_item_sec:
        print(f"  {per_item_sec:g}s per question, hard cap. No going back.")
    print("  Enter alone = skip (0 pts).  Wrong = -1.  'q' = end early.")
    print("=" * 64)
    try:
        input("  Press Enter when ready. ")
    except (EOFError, KeyboardInterrupt):
        print()
        session.elapsed = 0.0
        return session
    print()

    t_start = time.monotonic()
    deadline = t_start + minutes * 60

    for i, item in enumerate(items, 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print("\n  -- time --")
            break
        unit = f" {item.unit}" if item.unit else ""
        head = f"[{i}/{len(items)} {_mmss(remaining)}]"
        multiline = "\n" in item.prompt
        if multiline:
            print(f"{head}  {item.prompt}")
            if item.choices and item.kind != "rank":
                for letter, opt in zip("ABCDE", item.choices, strict=False):
                    print(f"        {letter}) {opt}")
            caret = (
                f"        answer ={unit} "
                if multiline
                else f"{head}  {item.prompt} ={unit} "
            )
        t0 = time.monotonic()
        while True:
            try:
                raw = input(caret)
            except (EOFError, KeyboardInterrupt):
                print()
                session.elapsed = time.monotonic() - t_start
                return session
            if raw.strip().lower() in {"q", "quit", "exit"}:
                session.elapsed = time.monotonic() - t_start
                return session
            try:
                verdict, points, shown = grade(item, raw)
                break
            except ParseError:
                print(f"       ? {_hint(item)}, or Enter to skip")

        dt = time.monotonic() - t0
        if per_item_sec and dt > per_item_sec and verdict != SKIP:
            # The real section cuts you off; a late answer scores nothing.
            print(f"       -- over {per_item_sec:g}s, not counted --")
            verdict, points = SKIP, 0.0

        session.attempts.append(
            Attempt(
                item.family,
                item.prompt,
                expected_text(item),
                shown,
                verdict,
                dt,
                points,
            )
        )

    session.elapsed = time.monotonic() - t_start
    return session


def report(
    session: Session, items: list[Item], target_sec: float | None = None
) -> None:
    s = session
    print()
    print("-" * 64)
    print(f"  RAW SCORE  {_pts(s.score)}")
    print(
        f"  {s.n_correct} correct   {s.n_wrong} wrong   "
        f"{s.n_skip} skipped   {s.n_unseen} not reached"
    )
    if s.attempted:
        print(
            f"  attempted {s.attempted}/{s.planned}   "
            f"accuracy on attempted {s.accuracy:.0%}"
        )
    times = [a.seconds for a in s.attempts]
    if times:
        line = (
            f"  elapsed {_mmss(s.elapsed)}   "
            f"median {statistics.median(times):.1f}s/item"
        )
        if s.elapsed > 5:
            line += f"   pace {len(times) / s.elapsed * 60:.1f} items/min"
        print(line)
    if target_sec and times:
        over = sum(t > target_sec for t in times)
        print(f"  {over}/{len(times)} items took longer than {target_sec:g}s")

    # per-family diagnostics, worst first
    fams: dict[str, list[Attempt]] = {}
    for a in s.attempts:
        fams.setdefault(a.family, []).append(a)
    rows = []
    for fam, group in fams.items():
        c = sum(a.verdict == CORRECT for a in group)
        w = sum(a.verdict == WRONG for a in group)
        sk = sum(a.verdict == SKIP for a in group)
        med = statistics.median(a.seconds for a in group)
        rows.append((c - w, fam, c, w, sk, med, len(group)))
    if rows:
        rows.sort(key=lambda r: (r[0] / r[6], -r[5]))
        print()
        print(f"  {'family':<20} {'ok':>3} {'wr':>3} {'sk':>3} {'med s':>6}")
        for _net, fam, c, w, sk, med, _n in rows:
            print(f"  {fam:<20} {c:>3} {w:>3} {sk:>3} {med:>6.1f}")

    misses = [a for a in s.attempts if a.verdict == WRONG]
    if misses:
        print()
        print("  MISSES")
        for a in misses[:20]:
            print(f"   {a.prompt} = {a.answer}   (you: {a.given})")
        if len(misses) > 20:
            print(f"   ... and {len(misses) - 20} more")

    skipped_notes = [
        (a, it)
        for a, it in zip(s.attempts, items, strict=False)
        if a.verdict == SKIP and it.note
    ]
    if skipped_notes:
        print()
        print("  SKIPPED WITH A HINT AVAILABLE")
        for a, it in skipped_notes[:8]:
            print(f"   {a.prompt} = {a.answer}   [{it.note}]")
    print("-" * 64)
