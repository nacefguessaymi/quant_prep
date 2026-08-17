"""Item bank for the Beat the Odds section.

Convention used throughout, stated explicitly in every prompt so there
is never ambiguity: "odds against a:b" means the event fails a ways and
succeeds b ways, so P(event) = b / (a + b).
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import Item

MILLI = F(1, 1000)
CENTI = F(1, 100)

_NICE = [
    (1, 1),
    (2, 1),
    (3, 1),
    (4, 1),
    (5, 1),
    (9, 1),
    (19, 1),
    (3, 2),
    (5, 2),
    (7, 2),
    (5, 3),
    (4, 3),
    (7, 5),
    (9, 5),
    (11, 4),
]


def odds_to_prob(rng: random.Random) -> Item:
    a, b = rng.choice(_NICE)
    return Item(
        "odds_to_prob",
        f"odds against {a}:{b} — probability (3 dp)",
        F(b, a + b),
        tol=MILLI,
    )


def prob_to_odds(rng: random.Random) -> Item:
    """Answer as the single number x in 'x:1 against'."""
    p = F(rng.choice([1, 1, 1, 2, 3, 4, 5, 6]), rng.choice([2, 4, 5, 8, 10, 20]))
    if p >= 1:
        p = F(1, 4)
    x = (1 - p) / p
    return Item(
        "prob_to_odds",
        f"p = {p} — odds against, as x:1",
        x,
        tol=MILLI,
        unit=":1",
    )


def dec_odds_to_prob(rng: random.Random) -> Item:
    d = rng.choice(
        [
            F(6, 5),
            F(5, 4),
            F(3, 2),
            F(7, 4),
            F(2),
            F(5, 2),
            F(3),
            F(4),
            F(5),
            F(10),
            F(21, 20),
        ]
    )
    return Item(
        "dec_odds_to_prob",
        f"decimal odds {float(d):g} — implied probability (3 dp)",
        1 / d,
        tol=MILLI,
    )


def prob_to_dec_odds(rng: random.Random) -> Item:
    p = F(rng.choice([5, 10, 20, 25, 40, 50, 60, 75, 80]), 100)
    return Item(
        "prob_to_dec_odds",
        f"p = {float(p):g} — fair decimal odds (3 dp)",
        1 / p,
        tol=MILLI,
    )


def payout(rng: random.Random) -> Item:
    a, b = rng.choice(_NICE)
    stake = rng.choice([10, 20, 40, 50, 100, 200])
    profit = F(stake * a, b)
    return Item(
        "payout",
        f"stake {stake} at {a}:{b} against — total return incl. stake",
        stake + profit,
        tol=CENTI,
        note="return, not profit",
    )


def overround(rng: random.Random) -> Item:
    """Two-way book: sum of implied probabilities minus 1, in %."""
    d1 = rng.choice([F(19, 10), F(17, 10), F(2), F(9, 5), F(3, 2), F(11, 5)])
    d2 = rng.choice([F(19, 10), F(21, 10), F(2), F(23, 10), F(5, 2), F(9, 5)])
    over = (1 / d1 + 1 / d2 - 1) * 100
    return Item(
        "overround",
        f"two-way book at decimal odds {float(d1):g} and {float(d2):g} — overround % (2 dp)",
        over,
        tol=CENTI,
        note="sum of implied probs minus 1",
    )


def complement(rng: random.Random) -> Item:
    a, b = rng.choice(_NICE)
    return Item(
        "odds_complement",
        f"odds against {a}:{b} — probability the event does NOT happen (3 dp)",
        F(a, a + b),
        tol=MILLI,
        note="which side did the question ask for",
    )


def two_indep(rng: random.Random) -> Item:
    p1 = F(rng.choice([1, 1, 2, 3]), rng.choice([2, 3, 4, 5]))
    p2 = F(rng.choice([1, 1, 2, 3]), rng.choice([2, 3, 4, 5]))
    p1, p2 = min(p1, F(4, 5)), min(p2, F(4, 5))
    return Item(
        "odds_two_indep",
        f"independent events, p = {p1} and {p2} — P(at least one) (3 dp)",
        1 - (1 - p1) * (1 - p2),
        tol=MILLI,
        note="complement of neither",
    )


ODDS_FAMILIES = (
    (odds_to_prob, 4),
    (prob_to_odds, 3),
    (dec_odds_to_prob, 3),
    (prob_to_dec_odds, 2),
    (payout, 3),
    (overround, 2),
    (complement, 3),
    (two_indep, 3),
)
