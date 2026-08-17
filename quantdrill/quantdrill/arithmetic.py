"""Item bank for the 80-in-8 style arithmetic section.

Every family here is deliberately trivial in isolation. The whole
difficulty of the real section is the six-second budget, so the bank is
tuned for *volume of clean reps*, not for cleverness.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import Item

MILLI = F(1, 1000)


# ---------------------------------------------------------------- chains


def add_sub(rng: random.Random) -> Item:
    n = rng.choice([2, 2, 3])
    first = rng.randint(11, 99)
    total = first
    parts = [str(first)]
    for _ in range(n - 1):
        v = rng.randint(11, 99)
        if rng.random() < 0.5:
            total += v
            parts.append(f"+ {v}")
        else:
            total -= v
            parts.append(f"- {v}")
    return Item("add_sub", " ".join(parts), F(total))


def complement_sub(rng: random.Random) -> Item:
    base = rng.choice([100, 1000, 1000, 10000])
    v = rng.randint(base // 10 + 1, base - 1)
    return Item("complement_sub", f"{base} - {v}", F(base - v))


def order_ops(rng: random.Random) -> Item:
    a, b, c = rng.randint(2, 12), rng.randint(2, 9), rng.randint(2, 9)
    shape = rng.randint(0, 3)
    if shape == 0:
        return Item("order_ops", f"{a} + {b} × {c}", F(a + b * c))
    if shape == 1:
        return Item("order_ops", f"{a * 4} - {b} × {c}", F(a * 4 - b * c))
    if shape == 2:
        return Item("order_ops", f"({a} + {b}) × {c}", F((a + b) * c))
    q = rng.randint(2, 12)
    return Item("order_ops", f"({q * c} + {c}) ÷ {c}", F(q + 1))


# ------------------------------------------------------- multiplication


def mult_2x1(rng: random.Random) -> Item:
    a, b = rng.randint(12, 99), rng.randint(3, 9)
    return Item("mult_2x1", f"{a} × {b}", F(a * b))


def mult_shortcut(rng: random.Random) -> Item:
    """The multipliers worth having a trick for, not a procedure."""
    m = rng.choice([9, 11, 11, 12, 15, 25, 25, 50, 99, 101])
    a = rng.randint(12, 88)
    return Item("mult_shortcut", f"{a} × {m}", F(a * m))


def square(rng: random.Random) -> Item:
    n = rng.randint(11, 30)
    return Item("square", f"{n}²", F(n * n))


def signed(rng: random.Random) -> Item:
    a, b = rng.randint(3, 14), rng.randint(3, 14)
    shape = rng.randint(0, 3)
    if shape == 0:
        return Item("signed", f"-{a} × {b}", F(-a * b))
    if shape == 1:
        return Item("signed", f"-{a} × -{b}", F(a * b))
    if shape == 2:
        return Item("signed", f"{a} - (-{b})", F(a + b))
    return Item("signed", f"-{a * 3} + {b}", F(-a * 3 + b))


# ------------------------------------------------------------- division


def div_exact(rng: random.Random) -> Item:
    b = rng.randint(3, 12)
    q = rng.randint(4, 24)
    return Item("div_exact", f"{b * q} ÷ {b}", F(q))


def missing_operand(rng: random.Random) -> Item:
    shape = rng.randint(0, 2)
    if shape == 0:
        b, q = rng.randint(3, 12), rng.randint(3, 15)
        return Item("missing_operand", f"{b} × __ = {b * q}", F(q))
    if shape == 1:
        a, s = rng.randint(11, 60), rng.randint(70, 140)
        return Item("missing_operand", f"__ + {a} = {s}", F(s - a))
    a, d = rng.randint(40, 99), rng.randint(11, 39)
    return Item("missing_operand", f"{a} - __ = {a - d}", F(d))


# ----------------------------------------------------- percent/fraction


def percent_of(rng: random.Random) -> Item:
    p = rng.choice([5, 10, 12, 15, 18, 20, 25, 30, 40, 50, 60, 75, 80, 90, 125])
    base = rng.choice([20, 40, 60, 80, 120, 150, 200, 240, 300, 400, 500, 800])
    return Item("percent_of", f"{p}% of {base}", F(p * base, 100))


def percent_ratio(rng: random.Random) -> Item:
    base = rng.choice([20, 25, 40, 50, 80, 125, 200, 250, 400, 500])
    p = rng.choice([5, 10, 15, 20, 25, 30, 40, 60, 75, 80, 120])
    part = F(p * base, 100)
    return Item("percent_ratio", f"{part} is what % of {base}", F(p), unit="%")


def fraction_of(rng: random.Random) -> Item:
    n, d = rng.choice(
        [
            (1, 2),
            (1, 3),
            (2, 3),
            (1, 4),
            (3, 4),
            (1, 5),
            (2, 5),
            (3, 5),
            (4, 5),
            (1, 6),
            (5, 6),
            (1, 8),
            (3, 8),
            (5, 8),
            (7, 8),
            (1, 12),
        ]
    )
    base = d * rng.randint(3, 16)
    return Item("fraction_of", f"{n}/{d} of {base}", F(n * base, d))


def frac_to_dec(rng: random.Random) -> Item:
    d = rng.choice([7, 7, 8, 8, 9, 9, 11, 11, 12, 16, 6, 3])
    n = rng.randint(1, d - 1)
    return Item(
        "frac_to_dec",
        f"{n}/{d} as a decimal (3 dp)",
        F(n, d),
        tol=MILLI,
        note="recall, don't divide",
    )


def dec_mult(rng: random.Random) -> Item:
    m, mf = rng.choice(
        [
            ("0.25", F(1, 4)),
            ("0.5", F(1, 2)),
            ("0.75", F(3, 4)),
            ("1.5", F(3, 2)),
            ("2.5", F(5, 2)),
            ("1.25", F(5, 4)),
            ("0.2", F(1, 5)),
            ("0.1", F(1, 10)),
        ]
    )
    base = rng.choice([12, 16, 20, 24, 32, 36, 40, 48, 60, 72, 80, 84, 96, 120])
    return Item("dec_mult", f"{m} × {base}", mf * base)


ARITHMETIC_FAMILIES = (
    (add_sub, 12),
    (complement_sub, 6),
    (order_ops, 7),
    (mult_2x1, 12),
    (mult_shortcut, 10),
    (square, 7),
    (signed, 6),
    (div_exact, 8),
    (missing_operand, 8),
    (percent_of, 9),
    (percent_ratio, 5),
    (fraction_of, 7),
    (frac_to_dec, 7),
    (dec_mult, 7),
)
