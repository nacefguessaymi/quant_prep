"""Item bank for the NumberLogic / sequence section.

This is a different skill from raw arithmetic: the work is *rule
recognition*, and the rules used in these batteries are a short, closed
list. Drilling the list is most of the preparation.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import Item


def _fmt(terms: list[int]) -> str:
    return ", ".join(str(t) for t in terms) + ", __"


def arith(rng: random.Random) -> Item:
    a = rng.randint(2, 30)
    d = rng.choice([3, 4, 6, 7, 8, 9, 11, 12, -4, -6, -7])
    terms = [a + i * d for i in range(6)]
    return Item("seq_arith", _fmt(terms), F(a + 6 * d), note="constant difference")


def geom(rng: random.Random) -> Item:
    a = rng.randint(2, 6)
    r = rng.choice([2, 2, 3, 3, 4, 5, -2, -3])
    terms = [a * r**i for i in range(5)]
    return Item("seq_geom", _fmt(terms), F(a * r**5), note="constant ratio")


def quadratic(rng: random.Random) -> Item:
    A = rng.randint(1, 3)
    B = rng.randint(-3, 5)
    C = rng.randint(0, 8)

    def f(n: int) -> int:
        return A * n * n + B * n + C

    terms = [f(n) for n in range(1, 7)]
    return Item(
        "seq_quadratic",
        _fmt(terms),
        F(f(7)),
        note="second difference constant",
    )


def cum_diff(rng: random.Random) -> Item:
    """Differences are themselves a simple sequence."""
    a = rng.randint(1, 12)
    d0 = rng.randint(1, 5)
    step = rng.choice([1, 2, 2, 3])
    terms = [a]
    d = d0
    for _ in range(5):
        terms.append(terms[-1] + d)
        d += step
    return Item("seq_cum_diff", _fmt(terms), F(terms[-1] + d), note="growing gaps")


def alt_ops(rng: random.Random) -> Item:
    """Alternating operations: +a then ×b."""
    x = rng.randint(2, 9)
    add = rng.randint(2, 9)
    mul = rng.choice([2, 3])
    terms = [x]
    for i in range(5):
        terms.append(terms[-1] + add if i % 2 == 0 else terms[-1] * mul)
    nxt = terms[-1] + add if len(terms) % 2 == 1 else terms[-1] * mul
    return Item("seq_alt_ops", _fmt(terms), F(nxt), note="alternating + then ×")


def interleaved(rng: random.Random) -> Item:
    """Two independent arithmetic sequences woven together."""
    a1, d1 = rng.randint(2, 20), rng.choice([3, 4, 5, 6, 8])
    a2, d2 = rng.randint(30, 60), rng.choice([-3, -5, -7, 4, 9])
    terms = []
    for i in range(3):
        terms.append(a1 + i * d1)
        terms.append(a2 + i * d2)
    return Item(
        "seq_interleaved",
        _fmt(terms),
        F(a1 + 3 * d1),
        note="two interleaved series",
    )


def fib_like(rng: random.Random) -> Item:
    a, b = rng.randint(1, 6), rng.randint(2, 9)
    terms = [a, b]
    for _ in range(4):
        terms.append(terms[-1] + terms[-2])
    return Item(
        "seq_fib", _fmt(terms), F(terms[-1] + terms[-2]), note="sum of prev two"
    )


def squares_offset(rng: random.Random) -> Item:
    k = rng.randint(-5, 6)
    mode = rng.choice(["sq", "sq", "cube"])
    if mode == "sq":
        terms = [n * n + k for n in range(1, 7)]
        nxt = 49 + k
    else:
        terms = [n**3 + k for n in range(1, 6)]
        nxt = 216 + k
    return Item("seq_power", _fmt(terms), F(nxt), note="powers offset by a constant")


def alt_sign(rng: random.Random) -> Item:
    a = rng.randint(2, 9)
    r = rng.choice([-2, -3])
    terms = [a * r**i for i in range(5)]
    return Item("seq_alt_sign", _fmt(terms), F(a * r**5), note="negative ratio")


def ratio_then_add(rng: random.Random) -> Item:
    """a_n = a_{n-1} * r + k — catches people who test only one rule."""
    while True:
        a = rng.randint(1, 6)
        r = rng.choice([2, 3])
        k = rng.choice([1, 2, 3, -1, 5])
        # a == a*r + k is a fixed point: every term identical, no rule to find
        if a * r + k != a:
            break
    terms = [a]
    for _ in range(5):
        terms.append(terms[-1] * r + k)
    return Item(
        "seq_affine", _fmt(terms), F(terms[-1] * r + k), note="×r then +k each step"
    )


SEQUENCE_FAMILIES = (
    (arith, 3),
    (geom, 3),
    (quadratic, 4),
    (cum_diff, 4),
    (alt_ops, 3),
    (interleaved, 4),
    (fib_like, 3),
    (squares_offset, 3),
    (alt_sign, 2),
    (ratio_then_add, 4),
)
