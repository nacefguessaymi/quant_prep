"""Independent verification of the item banks.

Pure functions only — no printing, no exit codes. Consumed by
``tests/test_banks.py`` under pytest and by ``quantdrill selftest``
when pytest is not on the path.

The dangerous bug class in a drill tool is a prompt that does not match
its stored answer — you would train yourself into an error. So this
re-derives the answer *from the printed prompt string*, using code paths
that do not touch the generators, and fails loudly on any mismatch.
"""

from __future__ import annotations

import math
import random
import re
from collections.abc import Callable
from fractions import Fraction as F

from .arithmetic import ARITHMETIC_FAMILIES
from .intervals import INTERVAL_FAMILIES
from .items import LETTERS, Item, correct_letter, grade
from .likelihood import LIKELIHOOD_FAMILIES
from .odds import ODDS_FAMILIES
from .orderbooks import ORDERBOOK_FAMILIES
from .sequences import SEQUENCE_FAMILIES
from .tables import TABLE_FAMILIES

TOL = 1e-9

_SUB = str.maketrans({"×": "*", "÷": "/", "−": "-"})


def _expr(prompt: str) -> float:
    e = prompt.translate(_SUB).replace("²", "**2").replace("³", "**3")
    e = re.sub(r"\^(\d+)", r"**\1", e)
    # eval is safe here: the input is a prompt this package generated, and
    # builtins are stripped. It is the point of the check — the expression
    # is re-evaluated independently of the generator that produced it.
    return float(eval(e, {"__builtins__": {}}, {}))


def _close(a: float | F, b: float | F) -> bool:
    return abs(float(a) - float(b)) <= TOL


# --------------------------------------------------------- arithmetic


def _check_arith(item: Item) -> str | None:
    fam, p = item.family, item.prompt

    if fam in {
        "add_sub",
        "complement_sub",
        "order_ops",
        "mult_2x1",
        "mult_shortcut",
        "square",
        "signed",
        "div_exact",
        "dec_mult",
    }:
        if not _close(_expr(p), item.answer):
            return f"expr {p!r} -> {_expr(p)} but stored {item.answer}"
        return None

    if fam == "percent_of":
        m = re.fullmatch(r"([\d.]+)% of ([\d.]+)", p)
        if not m:
            return f"unparsed {p!r}"
        want = F(m[1]) / 100 * F(m[2])
        return None if want == item.answer else f"{p!r}: {want} != {item.answer}"

    if fam == "percent_ratio":
        m = re.fullmatch(r"(\S+) is what % of ([\d.]+)", p)
        if not m:
            return f"unparsed {p!r}"
        want = F(m[1]) / F(m[2]) * 100
        return None if want == item.answer else f"{p!r}: {want} != {item.answer}"

    if fam == "fraction_of":
        m = re.fullmatch(r"(\d+)/(\d+) of (\d+)", p)
        if not m:
            return f"unparsed {p!r}"
        want = F(int(m[1]), int(m[2])) * int(m[3])
        if want.denominator != 1:
            return f"{p!r} is not a whole number: {want}"
        return None if want == item.answer else f"{p!r}: {want} != {item.answer}"

    if fam == "frac_to_dec":
        m = re.fullmatch(r"(\d+)/(\d+) as a decimal \(3 dp\)", p)
        if not m:
            return f"unparsed {p!r}"
        want = F(int(m[1]), int(m[2]))
        return None if want == item.answer else f"{p!r}: {want} != {item.answer}"

    if fam == "missing_operand":
        m = re.fullmatch(r"(\d+) × __ = (\d+)", p)
        if m:
            want = F(int(m[2]), int(m[1]))
            if want.denominator != 1:
                return f"{p!r} has non-integer solution"
            return None if want == item.answer else f"{p!r}: {want} != {item.answer}"
        m = re.fullmatch(r"__ \+ (\d+) = (\d+)", p)
        if m:
            want = F(int(m[2]) - int(m[1]))
            return None if want == item.answer else f"{p!r}: {want} != {item.answer}"
        m = re.fullmatch(r"(\d+) - __ = (\d+)", p)
        if m:
            want = F(int(m[1]) - int(m[2]))
            return None if want == item.answer else f"{p!r}: {want} != {item.answer}"
        return f"unparsed {p!r}"

    return f"no checker for family {fam}"


# ---------------------------------------------------------- sequences


def _terms(prompt: str) -> list[int]:
    body = prompt.replace(", __", "")
    return [int(t) for t in body.split(", ")]


def _check_seq(item: Item) -> str | None:
    terms = _terms(item.prompt)
    if len(terms) < 5:
        return f"only {len(terms)} terms shown: {item.prompt!r}"
    if item.answer.denominator != 1:
        return f"non-integer answer {item.answer}"
    full = terms + [int(item.answer)]
    fam = item.family

    if fam == "seq_arith":
        d = {b - a for a, b in zip(full, full[1:], strict=False)}
        return None if len(d) == 1 else f"differences not constant: {d}"

    if fam in {"seq_geom", "seq_alt_sign"}:
        r = {F(b, a) for a, b in zip(full, full[1:], strict=False) if a != 0}
        return None if len(r) == 1 else f"ratios not constant: {r}"

    if fam == "seq_quadratic":
        d1 = [b - a for a, b in zip(full, full[1:], strict=False)]
        d2 = [b - a for a, b in zip(d1, d1[1:], strict=False)]
        return None if len(set(d2)) == 1 else f"second differences vary: {d2}"

    if fam == "seq_cum_diff":
        d1 = [b - a for a, b in zip(full, full[1:], strict=False)]
        d2 = [b - a for a, b in zip(d1, d1[1:], strict=False)]
        return None if len(set(d2)) == 1 else f"gap growth not constant: {d2}"

    if fam == "seq_fib":
        bad = [i for i in range(2, len(full)) if full[i] != full[i - 1] + full[i - 2]]
        return None if not bad else f"fib rule broken at {bad}"

    if fam == "seq_affine":
        cands = {
            (F(c - b, b - a) if b != a else None)
            for a, b, c in zip(full, full[1:], full[2:], strict=False)
        }
        cands.discard(None)
        return None if len(cands) == 1 else f"affine ratio inconsistent: {cands}"

    if fam == "seq_interleaved":
        for start in (0, 1):
            leg = full[start::2]
            d = {b - a for a, b in zip(leg, leg[1:], strict=False)}
            if len(d) != 1:
                return f"leg {start} differences vary: {d}"
        return None

    if fam == "seq_alt_ops":
        adds = {b - a for a, b in zip(full[0::2], full[1::2], strict=False)}
        muls = {F(b, a) for a, b in zip(full[1::2], full[2::2], strict=False) if a != 0}
        if len(adds) != 1:
            return f"additive steps vary: {adds}"
        if len(muls) != 1:
            return f"multiplicative steps vary: {muls}"
        return None

    if fam == "seq_power":
        for k in range(-8, 9):
            if all(t - k == n**2 for n, t in enumerate(full, 1)):
                return None
            if all(t - k == n**3 for n, t in enumerate(full, 1)):
                return None
        return f"no power rule fits {full}"

    return f"no checker for family {fam}"


# --------------------------------------------------------------- odds


def _check_odds(item: Item) -> str | None:
    p, fam, ans = item.prompt, item.family, item.answer

    if fam in {"odds_to_prob", "odds_complement"}:
        m = re.match(r"odds against (\d+):(\d+)", p)
        if not m:
            return f"unparsed {p!r}"
        a, b = int(m[1]), int(m[2])
        want = F(b, a + b) if fam == "odds_to_prob" else F(a, a + b)
        return None if want == ans else f"{p!r}: {want} != {ans}"

    if fam == "prob_to_odds":
        m = re.match(r"p = (\S+) —", p)
        if not m:
            return f"unparsed {p!r}"
        pr = F(m[1])
        want = (1 - pr) / pr
        return None if want == ans else f"{p!r}: {want} != {ans}"

    if fam == "dec_odds_to_prob":
        m = re.match(r"decimal odds ([\d.]+) —", p)
        if not m:
            return f"unparsed {p!r}"
        return None if _close(1 / float(m[1]), ans) else f"{p!r}: != {ans}"

    if fam == "prob_to_dec_odds":
        m = re.match(r"p = ([\d.]+) —", p)
        if not m:
            return f"unparsed {p!r}"
        return None if _close(1 / float(m[1]), ans) else f"{p!r}: != {ans}"

    if fam == "payout":
        m = re.match(r"stake (\d+) at (\d+):(\d+) against", p)
        if not m:
            return f"unparsed {p!r}"
        stake, a, b = int(m[1]), int(m[2]), int(m[3])
        want = stake + F(stake * a, b)
        return None if want == ans else f"{p!r}: {want} != {ans}"

    if fam == "overround":
        m = re.match(r"two-way book at decimal odds ([\d.]+) and ([\d.]+)", p)
        if not m:
            return f"unparsed {p!r}"
        pct = (1 / float(m[1]) + 1 / float(m[2]) - 1) * 100
        return None if _close(pct, ans) else f"{p!r}: {pct} != {ans}"

    if fam == "odds_two_indep":
        m = re.match(r"independent events, p = (\S+) and (\S+) —", p)
        if not m:
            return f"unparsed {p!r}"
        p1, p2 = F(m[1]), F(m[2])
        want = 1 - (1 - p1) * (1 - p2)
        return None if want == ans else f"{p!r}: {want} != {ans}"

    return f"no checker for family {fam}"


# -------------------------------------------------------------- tables


def _check_tables(item: Item) -> str | None:
    p, fam, ans = item.prompt, item.family, item.answer
    if fam in {"tbl_squares", "tbl_cubes", "tbl_pow2"}:
        return None if _close(_expr(p), ans) else f"{p!r} != {ans}"
    if fam in {"tbl_reciprocal", "tbl_fracdec"}:
        m = re.match(r"(?:(\d+))?/?(\d+)/(\d+)? as a decimal", p)
        m = re.match(r"(\d+)/(\d+) as a decimal", p)
        if not m:
            return f"unparsed {p!r}"
        return None if F(int(m[1]), int(m[2])) == ans else f"{p!r} != {ans}"
    if fam == "tbl_pctfrac":
        m = re.match(r"(\S+) as a percentage", p)
        if not m:
            return f"unparsed {p!r}"
        return None if F(m[1]) * 100 == ans else f"{p!r} != {ans}"
    if fam == "tbl_prime":
        m = re.match(r"is (\d+) prime", p)
        if not m:
            return f"unparsed {p!r}"
        n = int(m[1])
        prime = n > 1 and all(n % k for k in range(2, int(n**0.5) + 1))
        return None if ans == F(1 if prime else 0) else f"{p!r} != {ans}"
    return f"no checker for family {fam}"


# ------------------------------------------------------- likelihood-list


def _check_likelihood(item: Item) -> str | None:
    """The stored ordering must be a real sort of the true probabilities.

    Where the prompt carries its own parameters the values are recomputed
    from the printed text; otherwise only the structure is checked. A tie
    is treated as a failure, because two orderings would then both be
    right and the drill would mark a correct answer wrong.
    """
    order = item.answer_text
    if sorted(order) != ["A", "B", "C"]:
        return f"ordering {order!r} is not a permutation of ABC"
    if item.kind != "rank":
        return f"likelihood item with kind {item.kind!r}"

    probs: dict[str, F] = {}
    p = item.prompt
    if item.family == "lk_dice_sum":
        for ltr, s in re.findall(r"([ABC])\) the two dice sum to (\d+)", p):
            probs[ltr] = F(6 - abs(7 - int(s)), 36)
    elif item.family == "lk_binomial":
        for ltr, k, n in re.findall(
            r"([ABC])\) exactly (\d+) heads in (\d+) fair flips", p
        ):
            probs[ltr] = F(math.comb(int(n), int(k)), 2 ** int(n))
    elif item.family == "lk_at_least_one":
        for ltr, n, pr in re.findall(
            r"([ABC])\) at least one success in (\d+) trials at p = (\S+)", p
        ):
            probs[ltr] = 1 - (1 - F(pr)) ** int(n)
    elif item.family == "lk_geometric":
        m = re.search(r"probability (\S+)\.", p)
        if not m:
            return f"unparsed geometric stem: {p!r}"
        pr = F(m[1])
        for ltr, k in re.findall(
            r"([ABC])\) the first success comes on trial (\d+)", p
        ):
            probs[ltr] = (1 - pr) ** (int(k) - 1) * pr
    elif item.family == "lk_collision":
        m = re.search(r"one of (\d+) equally likely", p)
        if not m:
            return f"unparsed collision stem: {p!r}"
        days = int(m[1])
        for ltr, mm in re.findall(r"([ABC])\) all (\d+) people land on different", p):
            q = F(1)
            for i in range(int(mm)):
                q *= F(days - i, days)
            probs[ltr] = q
    else:
        return None  # structural check only

    if len(probs) != 3:
        return f"{item.family}: parsed {len(probs)} of 3 options from {p!r}"
    if len({*probs.values()}) != 3:
        return f"{item.family}: tied probabilities {probs}"
    want = "".join(sorted(probs, key=lambda k: -probs[k]))
    return None if want == order else f"{item.family}: want {want}, stored {order}"


# ----------------------------------------------------------- orderbooks


def _check_orderbook(item: Item) -> str | None:
    """Recompute the best arbitrage straight off the printed board.

    This never consults the generator's intent, so a board whose numbers
    disagree with its stored profit is caught rather than drilled.
    """
    rows = re.findall(r"(\S+)\s+bid\s+(-?\d+)\s+ask\s+(-?\d+)", item.prompt)
    named = {r[0]: (int(r[1]), int(r[2])) for r in rows}
    combos = re.findall(
        r"(BASKET|BOX X|BOX Y)\s+bid\s+(-?\d+)\s+ask\s+(-?\d+)\s+= ([\w +]+)",
        item.prompt,
    )
    if not combos:
        return f"no combination row parsed from {item.prompt!r}"
    best = 0
    for _label, bid, ask, parts in combos:
        names = [n.strip() for n in parts.split("+")]
        if any(n not in named for n in names):
            return f"combination references an unlisted component: {names}"
        best = max(
            best,
            int(bid) - sum(named[n][1] for n in names),
            sum(named[n][0] for n in names) - int(ask),
        )
    truth = F(max(0, best))
    if truth != item.answer:
        return f"{item.family}: board gives {truth}, stored {item.answer}"
    if str(int(truth)) not in item.choices:
        return f"{item.family}: truth {truth} missing from {item.choices}"
    if "0" not in item.choices:
        return f"{item.family}: no zero option, so 'no arbitrage' is unsayable"
    if correct_letter(item) != LETTERS[item.choices.index(str(int(truth)))]:
        return f"{item.family}: closest-option letter disagrees with the truth"
    return None


# ------------------------------------------------------------- intervals


def _check_interval(item: Item) -> str | None:
    """Truth must be positive and finite, or lower/upper scoring is undefined."""
    if item.kind != "interval":
        return f"interval item with kind {item.kind!r}"
    if item.answer <= 0:
        return f"{item.family}: non-positive truth {item.answer} for {item.prompt!r}"
    if not item.note:
        return f"{item.family}: no anchor note, nothing to learn from a miss"
    if "[lower upper]" not in item.prompt:
        return f"{item.family}: prompt does not ask for a bracket"
    # a tight bracket must score well and a wrong one must score zero
    t = item.answer
    hit = grade(item, f"{float(t) * 0.9} {float(t) * 1.1}")
    miss = grade(item, f"{float(t) * 2} {float(t) * 3}")
    if hit[0] != "correct" or hit[1] < 0.7:
        return f"{item.family}: tight bracket scored {hit}"
    if miss[1] != 0.0:
        return f"{item.family}: a missed bracket scored {miss}"
    return None


BANKS = (
    ("arithmetic", ARITHMETIC_FAMILIES, _check_arith),
    ("sequences", SEQUENCE_FAMILIES, _check_seq),
    ("odds", ODDS_FAMILIES, _check_odds),
    ("tables", TABLE_FAMILIES, _check_tables),
    ("likelihood", LIKELIHOOD_FAMILIES, _check_likelihood),
    ("orderbooks", ORDERBOOK_FAMILIES, _check_orderbook),
    ("intervals", INTERVAL_FAMILIES, _check_interval),
)


def sweep(
    gen: Callable[[random.Random], Item],
    checker: Callable[[Item], str | None],
    reps: int,
    seed: int,
) -> list[str]:
    """Generate ``reps`` items and return every checker complaint."""
    rng = random.Random(seed)
    out: list[str] = []
    for _ in range(reps):
        problem = checker(gen(rng))
        if problem:
            out.append(problem)
    return out


def all_generators() -> list[
    tuple[str, Callable[..., Item], Callable[[Item], str | None]]
]:
    """Flat (bank, generator, checker) list for parametrized testing."""
    return [
        (bank, gen, checker) for bank, families, checker in BANKS for gen, _ in families
    ]
