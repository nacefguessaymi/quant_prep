"""Every generated item must agree with its own printed prompt.

The checkers live in ``quantdrill.checks`` and re-derive each answer from
the prompt string using parsers that never touch the generators. That
shared module is also what ``quantdrill selftest`` runs, so there is one
source of truth and no chance of the pytest path and the offline path
disagreeing about what "correct" means.
"""

from __future__ import annotations

import random
from collections.abc import Callable

import pytest

from quantdrill.checks import all_generators, sweep
from quantdrill.items import Item

Gen = Callable[[random.Random], Item]
Checker = Callable[[Item], str | None]

REPS = 400
SEEDS = (20260816, 7, 99991)

GENERATORS = all_generators()
IDS = [f"{bank}-{gen.__name__}" for bank, gen, _ in GENERATORS]


@pytest.mark.parametrize(("bank", "gen", "checker"), GENERATORS, ids=IDS)
@pytest.mark.parametrize("seed", SEEDS)
def test_prompt_matches_answer(
    bank: str, gen: Gen, checker: Checker, seed: int
) -> None:
    problems = sweep(gen, checker, REPS, seed)
    assert not problems, f"{bank}/{gen.__name__}: {problems[:3]}"


@pytest.mark.parametrize(("bank", "gen", "checker"), GENERATORS, ids=IDS)
def test_generator_is_deterministic_under_seed(
    bank: str, gen: Gen, checker: Checker
) -> None:
    """Reproducible item sets matter: a run is only comparable to another
    run if --seed pins the same 80 questions."""
    a = [gen(random.Random(4242)) for _ in range(20)]
    b = [gen(random.Random(4242)) for _ in range(20)]
    assert [i.prompt for i in a] == [i.prompt for i in b]


@pytest.mark.parametrize(("bank", "gen", "checker"), GENERATORS, ids=IDS)
def test_no_degenerate_items(bank: str, gen: Gen, checker: Checker) -> None:
    """Guards the fixed-point class of bug: a sequence whose terms are all
    identical has no findable rule, and a prompt with no rule teaches
    nothing. Also catches empty prompts and absurd magnitudes."""
    rng = random.Random(31337)
    for _ in range(300):
        item = gen(rng)
        assert item.prompt.strip(), f"{gen.__name__} emitted an empty prompt"
        assert item.family, f"{gen.__name__} emitted an item with no family"
        if bank != "intervals":
            # Intervals is deliberately unbounded — Avogadro's number and the
            # mass of a proton are both legitimate answers there.
            assert abs(item.answer) < 10**7, (
                f"{gen.__name__}: {item.prompt} -> {item.answer}"
            )
        if bank == "sequences":
            terms = item.prompt.replace(", __", "").split(", ")
            assert len(set(terms)) > 1, f"constant sequence: {item.prompt}"
