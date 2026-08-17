"""Item bank for the Orderbooks section.

You are shown bids and asks on single items and on baskets built from
them, and asked whether a set of trades locks in a profit. There are only
ever two shapes to check, and checking both is the whole skill:

    1. basket BID  >  sum of component ASKS   ->  buy the parts, sell the basket
    2. basket ASK  <  sum of component BIDS   ->  buy the basket, sell the parts

Everything else is arithmetic. The trap is the convention: you always buy
at the ask and sell at the bid, so a board that looks profitable when you
read the wrong column is the most common way to lose a point here.

Each board's answer is the profit of the best available trade, in cents,
and zero when no arbitrage exists. Boards with no arbitrage are generated
deliberately and often — the section is a detection task, and a candidate
who assumes every board is profitable is being farmed.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import CHOICE, Item

_NAMES = (
    "Bolts",
    "Cogs",
    "Dials",
    "Ingots",
    "Jars",
    "Kegs",
    "Lamps",
    "Masts",
    "Nails",
    "Prisms",
    "Reels",
    "Spools",
)


def _board(
    rng: random.Random, n_parts: int
) -> tuple[list[tuple[str, int, int]], int, int, str]:
    """Build components with (name, bid, ask) plus a basket bid/ask.

    Spreads are kept realistic (ask > bid) and the basket is priced either
    inside the no-arbitrage band or deliberately outside it.
    """
    names = rng.sample(_NAMES, n_parts)
    parts: list[tuple[str, int, int]] = []
    for name in names:
        mid = rng.randint(20, 400)
        half = rng.randint(1, 6)
        parts.append((name, mid - half, mid + half))

    sum_bids = sum(b for _, b, _ in parts)
    sum_asks = sum(a for _, _, a in parts)

    mode = rng.choice(["none", "none", "sell_basket", "buy_basket"])
    if mode == "sell_basket":
        # basket bid above the cost of assembling it from asks
        edge = rng.randint(2, 25)
        basket_bid = sum_asks + edge
        basket_ask = basket_bid + rng.randint(1, 8)
    elif mode == "buy_basket":
        # basket ask below what the parts can be sold for at their bids
        edge = rng.randint(2, 25)
        basket_ask = sum_bids - edge
        basket_bid = basket_ask - rng.randint(1, 8)
    else:
        # strictly inside the band: no trade in either direction
        lo, hi = sum_bids, sum_asks
        if hi - lo < 4:
            return _board(rng, n_parts)
        basket_bid = rng.randint(lo, hi - 2)
        basket_ask = rng.randint(basket_bid + 1, hi - 1)
    return parts, basket_bid, basket_ask, mode


def _profit(parts: list[tuple[str, int, int]], basket_bid: int, basket_ask: int) -> int:
    """Best profit over the two directions, floored at zero.

    Computed from the board itself rather than from the generator's `mode`,
    so the stored answer cannot drift from the numbers actually printed.
    """
    sell_basket = basket_bid - sum(a for _, _, a in parts)
    buy_basket = sum(b for _, b, _ in parts) - basket_ask
    return max(0, sell_basket, buy_basket)


def _options(rng: random.Random, truth: int) -> tuple[str, ...]:
    """Five options including 0, since 'no arbitrage' must always be sayable."""
    opts = {0, truth}
    while len(opts) < 5:
        noise = truth + rng.choice([-9, -6, -4, -3, -2, 2, 3, 4, 6, 9, 12])
        if noise > 0:
            opts.add(noise)
        else:
            opts.add(rng.randint(1, 40))
    return tuple(str(v) for v in sorted(opts))


def basket(rng: random.Random) -> Item:
    n_parts = rng.choice([2, 2, 3, 3, 4])
    parts, basket_bid, basket_ask, _ = _board(rng, n_parts)
    truth = _profit(parts, basket_bid, basket_ask)
    names = " + ".join(name for name, _, _ in parts)

    rows = "\n".join(
        f"        {name:<8} bid {bid:>4}   ask {ask:>4}" for name, bid, ask in parts
    )
    prompt = (
        "Board (you buy at the ask, sell at the bid):\n"
        f"{rows}\n"
        f"        {'BASKET':<8} bid {basket_bid:>4}   ask {basket_ask:>4}"
        f"   = {names}\n"
        "        best locked-in profit?"
    )
    return Item(
        family=f"ob_basket{n_parts}",
        prompt=prompt,
        answer=F(truth),
        kind=CHOICE,
        choices=_options(rng, truth),
        note="check basket bid vs sum of asks, then basket ask vs sum of bids",
    )


def pair_swap(rng: random.Random) -> Item:
    """Two baskets sharing a component: the cheapest real board with a
    two-step trade, and the one candidates most often misread."""
    a, b, c = rng.sample(_NAMES, 3)
    mid_a, mid_b, mid_c = (rng.randint(30, 200) for _ in range(3))
    ha, hb, hc = (rng.randint(1, 5) for _ in range(3))
    rows = [
        (a, mid_a - ha, mid_a + ha),
        (b, mid_b - hb, mid_b + hb),
        (c, mid_c - hc, mid_c + hc),
    ]

    # basket X = a + b, basket Y = b + c, priced independently
    profitable = rng.random() < 0.5
    x_ask_cost = rows[0][2] + rows[1][2]
    y_bid_value = rows[1][1] + rows[2][1]
    if profitable:
        x_bid = x_ask_cost + rng.randint(3, 20)
        x_ask = x_bid + rng.randint(1, 6)
    else:
        x_bid = rng.randint(rows[0][1] + rows[1][1], x_ask_cost - 1)
        x_ask = x_bid + rng.randint(1, 6)
    y_ask = y_bid_value + rng.randint(1, 12)
    y_bid = y_ask - rng.randint(1, 6)

    truth = max(
        0,
        x_bid - x_ask_cost,
        rows[0][1] + rows[1][1] - x_ask,
        y_bid - (rows[1][2] + rows[2][2]),
        rows[1][1] + rows[2][1] - y_ask,
    )
    body = "\n".join(f"        {n:<8} bid {bd:>4}   ask {ak:>4}" for n, bd, ak in rows)
    prompt = (
        "Board (you buy at the ask, sell at the bid):\n"
        f"{body}\n"
        f"        {'BOX X':<8} bid {x_bid:>4}   ask {x_ask:>4}   = {a} + {b}\n"
        f"        {'BOX Y':<8} bid {y_bid:>4}   ask {y_ask:>4}   = {b} + {c}\n"
        "        best locked-in profit?"
    )
    return Item(
        family="ob_two_boxes",
        prompt=prompt,
        answer=F(truth),
        kind=CHOICE,
        choices=_options(rng, truth),
        note="four checks: each box against its own parts, both directions",
    )


ORDERBOOK_FAMILIES = (
    (basket, 7),
    (pair_swap, 3),
)
