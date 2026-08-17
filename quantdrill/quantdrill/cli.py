"""Command line interface.

Import discipline matters here. The drill commands must reach
``quantdrill.runner`` without importing polars, pydantic, or loguru, so a
broken environment cannot cost a sitting. ``stats`` imports the analysis
layer lazily, inside the branch that needs it.
"""

from __future__ import annotations

import argparse
import random
import sys
from collections.abc import Sequence
from typing import Final, TypedDict

from . import store
from .arithmetic import ARITHMETIC_FAMILIES
from .intervals import INTERVAL_FAMILIES
from .items import Item
from .likelihood import LIKELIHOOD_FAMILIES
from .odds import ODDS_FAMILIES
from .orderbooks import ORDERBOOK_FAMILIES
from .runner import Bank, build_items, report, run
from .sequences import SEQUENCE_FAMILIES
from .tables import TABLE_FAMILIES


class Preset(TypedDict):
    families: Bank
    items: int
    minutes: float
    target: float
    banner: str
    per_item: float | None


# Section counts and timings drift by recruiting cycle. These are the
# commonly reported shapes, not confirmed figures — override with
# --items / --minutes if the real test differs.
PRESETS: Final[dict[str, Preset]] = {
    # --- the five sections actually on the US QR Grad PhD 2026/27 assessment
    "odds": {
        "families": ODDS_FAMILIES,
        "items": 16,
        "minutes": 25.0,
        "target": 90.0,
        "per_item": 90.0,
        "banner": "Probability/EV. Multiple choice, closest value, no going back.",
    },
    "numberlogic": {
        "families": SEQUENCE_FAMILIES,
        "items": 15,
        "minutes": 25.0,
        "target": 90.0,
        "per_item": None,
        "banner": "One 25:00 clock. Bank the gettable ones, skip the last few.",
    },
    "likelihood": {
        "families": LIKELIHOOD_FAMILIES,
        "items": 18,
        "minutes": 25.0,
        "target": 70.0,
        "per_item": 80.0,
        "banner": "Rank most -> least likely, e.g. BAC. No numbers required.",
    },
    "intervals": {
        "families": INTERVAL_FAMILIES,
        "items": 15,
        "minutes": 15.0,
        "target": 55.0,
        "per_item": None,
        "banner": "Score = lower/upper on a hit, 0 on a miss. Aim upper/lower ~ 2.",
    },
    "orderbooks": {
        "families": ORDERBOOK_FAMILIES,
        "items": 20,
        "minutes": 15.0,
        "target": 40.0,
        "per_item": None,
        "banner": "Buy at ask, sell at bid. Check both directions. Many boards are flat.",
    },
    # --- support drills, not sections on this assessment
    "80in8": {
        "families": ARITHMETIC_FAMILIES,
        "items": 80,
        "minutes": 8.0,
        "target": 6.0,
        "per_item": None,
        "banner": "Not on this assessment. General speed conditioning only.",
    },
    "tables": {
        "families": TABLE_FAMILIES,
        "items": 40,
        "minutes": 4.0,
        "target": 2.5,
        "per_item": None,
        "banner": "Recall only. Over 2s means you are still computing.",
    },
}

DRILLS: Final[tuple[str, ...]] = tuple(PRESETS)
# The real battery order, ~1h45m of clock. Breaks between sections are
# allowed on the real thing, so `full` is a stamina check, not a rehearsal.
FULL_ORDER: Final[tuple[str, ...]] = (
    "odds",
    "numberlogic",
    "likelihood",
    "intervals",
    "orderbooks",
)
COMMANDS: Final[tuple[str, ...]] = ("full", "log", "stats", "selftest")


def _one(name: str, args: argparse.Namespace, seed: int) -> float:
    cfg = PRESETS[name]
    rng = random.Random(seed)
    count: int = args.items or cfg["items"]
    minutes: float = args.minutes or cfg["minutes"]
    items: list[Item] = build_items(cfg["families"], count, rng)

    session = run(
        name,
        items,
        minutes,
        seed,
        banner=cfg["banner"],
        per_item_sec=cfg["per_item"],
    )
    report(session, items, target_sec=cfg["target"])

    if not args.no_log:
        home = store.write_session(session.to_summary(), session.to_attempt_rows())
        print(f"  logged to {home}")
    return session.score


def _stats(args: argparse.Namespace) -> int:
    try:
        from . import analyze
    except ImportError as exc:
        print(
            f"  analysis env unavailable ({exc.name}); showing the plain log instead."
        )
        print("  pixi install   # then: pixi run stats")
        store.quick_log(args.last, args.only)
        return 1
    analyze.summary(args.only, args.last)
    return 0


def _selftest(args: argparse.Namespace) -> int:
    from .checks import all_generators, sweep

    failures: list[str] = []
    total = 0
    for bank, gen, checker in all_generators():
        problems = sweep(gen, checker, args.reps, seed=20260816)
        total += args.reps
        failures.extend(f"[{bank}/{gen.__name__}] {p}" for p in problems[:2])
        mark = "FAIL" if problems else "ok"
        print(f"  {mark:>4}  {bank}/{gen.__name__:<16} {args.reps}")
    print(f"\n  {total} items checked, {len(failures)} failures")
    for f in failures[:30]:
        print(f"   ! {f}")
    return 1 if failures else 0


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="quantdrill",
        description="Offline timed drills for mental-math trading assessments.",
    )
    p.add_argument("drill", choices=[*DRILLS, *COMMANDS], help="drill or command")
    p.add_argument("--items", type=int, default=None, help="override item count")
    p.add_argument("--minutes", type=float, default=None, help="override time limit")
    p.add_argument("--seed", type=int, default=None, help="reproducible item set")
    p.add_argument("--no-log", action="store_true", help="do not write to the log")
    p.add_argument("--last", type=int, default=20, help="log/stats: sessions to show")
    p.add_argument("--only", default=None, help="log/stats: filter to one drill")
    p.add_argument("--reps", type=int, default=400, help="selftest: items per family")
    args = p.parse_args(argv)

    if args.drill == "log":
        store.quick_log(args.last, args.only)
        return 0
    if args.drill == "stats":
        return _stats(args)
    if args.drill == "selftest":
        return _selftest(args)

    seed = args.seed if args.seed is not None else random.randrange(10**6)

    if args.drill == "full":
        args.items = None  # each section keeps its own preset shape
        args.minutes = None
        total = sum(_one(name, args, seed + i) for i, name in enumerate(FULL_ORDER))
        print(f"\n  FULL SIMULATION TOTAL  {total:+.2f}\n")
        return 0

    _one(args.drill, args, seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
