"""Pure-recall drills.

These are not problems. If any of them takes more than about two
seconds, it is still being computed rather than recalled, and that gap
is where the 80-in-8 clock is actually lost.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import Item

MILLI = F(1, 1000)


def squares(rng: random.Random) -> Item:
    n = rng.randint(2, 30)
    return Item("tbl_squares", f"{n}²", F(n * n))


def cubes(rng: random.Random) -> Item:
    n = rng.randint(2, 12)
    return Item("tbl_cubes", f"{n}³", F(n**3))


def reciprocals(rng: random.Random) -> Item:
    d = rng.choice([3, 6, 7, 7, 8, 9, 11, 11, 12, 13, 16])
    return Item("tbl_reciprocal", f"1/{d} as a decimal (3 dp)", F(1, d), tol=MILLI)


def sevenths_etc(rng: random.Random) -> Item:
    d = rng.choice([7, 7, 8, 9, 11, 12])
    n = rng.randint(2, d - 1)
    return Item("tbl_fracdec", f"{n}/{d} as a decimal (3 dp)", F(n, d), tol=MILLI)


def powers_two(rng: random.Random) -> Item:
    k = rng.randint(5, 16)
    return Item("tbl_pow2", f"2^{k}", F(2**k))


def pct_frac(rng: random.Random) -> Item:
    """Percent to fraction-of-one, as a 3dp decimal."""
    p = rng.choice(
        [
            F(1, 8),
            F(3, 8),
            F(5, 8),
            F(7, 8),
            F(1, 6),
            F(5, 6),
            F(1, 3),
            F(2, 3),
            F(1, 7),
            F(2, 7),
            F(1, 9),
            F(4, 9),
        ]
    )
    return Item("tbl_pctfrac", f"{p} as a percentage (2 dp)", p * 100, tol=F(1, 100))


def prime_check(rng: random.Random) -> Item:
    """Answer 1 for prime, 0 for composite. Cheap, and it shows up."""
    n = rng.randint(41, 199)
    prime = all(n % k for k in range(2, int(n**0.5) + 1))
    return Item("tbl_prime", f"is {n} prime?  1 = yes, 0 = no", F(1 if prime else 0))


TABLE_FAMILIES = (
    (squares, 6),
    (cubes, 4),
    (reciprocals, 4),
    (sevenths_etc, 5),
    (powers_two, 4),
    (pct_frac, 4),
    (prime_check, 3),
)
