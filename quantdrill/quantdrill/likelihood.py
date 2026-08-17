"""Item bank for the Likelihood-list section.

The task is to rank three outcomes from most to least likely. You are not
asked for any number, which changes the work: the fast route is a
dominance or symmetry argument, not three probability computations. Every
family here is built so that a comparison is available without arithmetic
— and the exact values are still computed, so the drill can tell you when
your ordering was wrong.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction as F

from .items import RANK, Item

LETTERS = "ABC"


def _rank_item(family: str, stem: str, options: list[tuple[str, F]], note: str) -> Item:
    """Label options A/B/C in the order shown and store the true ordering.

    Ties are avoided at generation time: a tie would make two orderings
    equally right and the drill would mark a correct answer wrong.
    """
    labelled = list(zip(LETTERS, options, strict=True))
    order = sorted(labelled, key=lambda t: (-t[1][1], t[0]))
    body = "\n".join(f"        {ltr}) {text}" for ltr, (text, _) in labelled)
    prompt = f"{stem}\n{body}\n        most -> least likely"
    return Item(
        family=family,
        prompt=prompt,
        answer=order[0][1][1],
        kind=RANK,
        choices=tuple(LETTERS),
        answer_text="".join(ltr for ltr, _ in order),
        note=note,
    )


def _distinct(values: list[F]) -> bool:
    return len({*values}) == len(values)


def coin_runs(rng: random.Random) -> Item:
    """P(exactly k heads) in n fair flips. Binomial peaks in the middle."""
    n = rng.choice([6, 8, 10])
    ks = rng.sample(range(n + 1), 3)
    opts = [
        (f"exactly {k} heads in {n} fair flips", F(math.comb(n, k), 2**n)) for k in ks
    ]
    if not _distinct([v for _, v in opts]):
        return coin_runs(rng)
    return _rank_item(
        "lk_binomial",
        "A fair coin is flipped.",
        opts,
        "binomial peaks at n/2 and is symmetric",
    )


def dice_sums(rng: random.Random) -> Item:
    """P(sum = s) with two dice. The 7-peaked triangle, no computation."""
    sums = rng.sample([2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 3)
    counts = {s: 6 - abs(7 - s) for s in sums}
    opts = [(f"the two dice sum to {s}", F(counts[s], 36)) for s in sums]
    if not _distinct([v for _, v in opts]):
        return dice_sums(rng)
    return _rank_item(
        "lk_dice_sum",
        "Two fair six-sided dice are rolled.",
        opts,
        "count of ways is 6 - |7 - s|",
    )


def at_least_one(rng: random.Random) -> Item:
    """P(at least one success) as trials and per-trial odds both vary."""
    cases = rng.sample(
        [
            (2, F(1, 2)),
            (3, F(1, 3)),
            (4, F(1, 4)),
            (6, F(1, 6)),
            (2, F(1, 6)),
            (5, F(1, 10)),
            (10, F(1, 20)),
            (3, F(1, 4)),
        ],
        3,
    )
    opts = [
        (f"at least one success in {n} trials at p = {p}", 1 - (1 - p) ** n)
        for n, p in cases
    ]
    if not _distinct([v for _, v in opts]):
        return at_least_one(rng)
    return _rank_item(
        "lk_at_least_one",
        "Independent trials.",
        opts,
        "compare (1-p)^n, smaller means more likely",
    )


def draws_without_replacement(rng: random.Random) -> Item:
    """Hypergeometric shapes. Ratio comparison, not full computation."""
    total = rng.choice([10, 12, 15])
    good = rng.choice([3, 4, 5])
    ks = rng.sample([1, 2, 3], 3)
    draw = rng.choice([3, 4])
    opts = []
    for k in ks:
        if k > draw or k > good:
            return draws_without_replacement(rng)
        p = F(
            math.comb(good, k) * math.comb(total - good, draw - k),
            math.comb(total, draw),
        )
        opts.append((f"exactly {k} of the {good} marked items among {draw} draws", p))
    if not _distinct([v for _, v in opts]):
        return draws_without_replacement(rng)
    return _rank_item(
        "lk_hypergeom",
        f"An urn holds {total} items, {good} of them marked. {draw} are drawn without replacement.",
        opts,
        "hypergeometric: most likely k is near draw*good/total",
    )


def birthday_style(rng: random.Random) -> Item:
    """P(all distinct) as group size grows — the collision intuition."""
    days = rng.choice([12, 20, 30])
    sizes = rng.sample([2, 3, 4, 5, 6], 3)
    opts = []
    for m in sizes:
        p = F(1)
        for i in range(m):
            p *= F(days - i, days)
        opts.append((f"all {m} people land on different values", p))
    if not _distinct([v for _, v in opts]):
        return birthday_style(rng)
    return _rank_item(
        "lk_collision",
        f"Each person independently picks one of {days} equally likely values.",
        opts,
        "more people can only lower P(all distinct)",
    )


def conditional_swap(rng: random.Random) -> Item:
    """P(A|B) vs P(B|A) vs P(A and B) — the base-rate ordering trap.

    P(A and B) is always the smallest of the three, which is a free point
    if you notice it and a lost one if you start computing.
    """
    pa = F(rng.choice([1, 2, 3]), rng.choice([4, 5, 10]))
    pb = F(rng.choice([1, 2, 3]), rng.choice([4, 5, 10]))
    if pa == pb or pa >= 1 or pb >= 1:
        return conditional_swap(rng)
    joint = pa * pb  # independence, so the conditionals collapse to the marginals
    opts = [
        ("P(A given B)", pa),
        ("P(B given A)", pb),
        ("P(A and B)", joint),
    ]
    if not _distinct([v for _, v in opts]):
        return conditional_swap(rng)
    return _rank_item(
        "lk_conditional",
        f"A and B are independent, P(A) = {pa}, P(B) = {pb}.",
        opts,
        "the joint is never larger than either conditional",
    )


def waiting_time(rng: random.Random) -> Item:
    """P(first success on trial k) — geometric is always decreasing in k."""
    p = F(1, rng.choice([2, 3, 4, 6]))
    ks = sorted(rng.sample([1, 2, 3, 4, 5], 3))
    opts = [
        (f"the first success comes on trial {k}", (1 - p) ** (k - 1) * p) for k in ks
    ]
    if not _distinct([v for _, v in opts]):
        return waiting_time(rng)
    return _rank_item(
        "lk_geometric",
        f"Independent trials, each succeeding with probability {p}.",
        opts,
        "geometric pmf falls monotonically in k — earliest is likeliest",
    )


LIKELIHOOD_FAMILIES = (
    (coin_runs, 4),
    (dice_sums, 4),
    (at_least_one, 4),
    (draws_without_replacement, 3),
    (birthday_style, 3),
    (conditional_swap, 3),
    (waiting_time, 3),
)
