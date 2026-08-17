"""Core item type and answer parsing."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

ZERO = Fraction(0)


@dataclass(frozen=True)
class Item:
    """A single drill question.

    prompt   : what gets shown, without the trailing '= '
    answer   : the exact/true value as a Fraction
    tol      : absolute tolerance (0 = exact match required)
    unit     : suffix shown after the input caret, e.g. '%' or ':1'
    kind     : how the answer is given and graded, see grade()
    choices  : option labels for 'choice' and 'rank' kinds
    answer_text : the expected non-numeric answer, e.g. 'BAC' for a ranking
    """

    family: str
    prompt: str
    answer: Fraction
    tol: Fraction = ZERO
    unit: str = ""
    note: str = ""
    kind: str = "numeric"
    choices: tuple[str, ...] = ()
    answer_text: str = ""


NUMERIC, CHOICE, RANK, INTERVAL = "numeric", "choice", "rank", "interval"
LETTERS = "ABCDE"


class ParseError(ValueError):
    pass


def parse_answer(raw: str) -> Fraction | None:
    """Return a Fraction, or None for a deliberate skip.

    Accepts integers, decimals, fractions ('3/8'), signed values, and
    trailing % or ':1' noise. Raises ParseError on garbage so the runner
    can re-prompt instead of silently marking it wrong.
    """
    s = raw.strip().replace(",", "").replace("_", "")
    if not s:
        return None
    s = s.rstrip("%").strip()
    if s.endswith(":1"):
        s = s[:-2].strip()
    if not s:
        return None
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        pass
    try:
        return Fraction(float(s))  # handles 1.5e2 etc.
    except (ValueError, OverflowError):
        raise ParseError(raw) from None


def is_correct(item: Item, given: Fraction) -> bool:
    if item.tol == 0:
        return given == item.answer
    return abs(given - item.answer) <= item.tol


# --------------------------------------------------------------- grading

CORRECT, WRONG, SKIP = "correct", "wrong", "skip"


def correct_letter(item: Item) -> str:
    """For a 'choice' item, the option closest to the true value.

    Beat the Odds is multiple choice with 'pick the closest value', so the
    graded answer is not the exact number — it is which option the exact
    number is nearest to.
    """
    best = min(
        range(len(item.choices)),
        key=lambda i: abs(Fraction(item.choices[i]) - item.answer),
    )
    return LETTERS[best]


def expected_text(item: Item) -> str:
    """What a correct answer looks like, for the post-session review."""
    if item.kind == CHOICE:
        letter = correct_letter(item)
        idx = LETTERS.index(letter)
        return f"{letter} ({item.choices[idx]})"
    if item.kind == RANK:
        return item.answer_text
    if item.kind == INTERVAL:
        return f"{float(item.answer):.4g}"
    if item.answer.denominator == 1:
        return str(item.answer.numerator)
    return f"{item.answer}  ({float(item.answer):.4g})"


def parse_interval(raw: str) -> tuple[Fraction, Fraction]:
    """Accept 'lo hi' or 'lo,hi'. Order is normalised, so a flipped pair is
    not silently scored as a miss."""
    parts = [p for p in raw.replace(",", " ").split() if p]
    if len(parts) != 2:
        raise ParseError(raw)
    lo, hi = (parse_answer(p) for p in parts)
    if lo is None or hi is None:
        raise ParseError(raw)
    return (lo, hi) if lo <= hi else (hi, lo)


def grade(item: Item, raw: str) -> tuple[str, float, str]:
    """Return (verdict, points, normalised answer as shown in the review).

    Points are a float because Intervals is scored continuously: a hit is
    worth lower/upper, so a tight bracket beats a safe wide one. Every
    other kind is the usual +1 / -1 / 0.
    """
    text = raw.strip()
    if not text:
        return SKIP, 0.0, ""

    if item.kind == CHOICE:
        letter = text.upper()
        if letter not in LETTERS[: len(item.choices)]:
            raise ParseError(raw)
        ok = letter == correct_letter(item)
        return (CORRECT, 1.0, letter) if ok else (WRONG, -1.0, letter)

    if item.kind == RANK:
        order = text.upper().replace(" ", "").replace(">", "")
        if sorted(order) != sorted(item.answer_text):
            raise ParseError(raw)
        ok = order == item.answer_text
        return (CORRECT, 1.0, order) if ok else (WRONG, -1.0, order)

    if item.kind == INTERVAL:
        lo, hi = parse_interval(raw)
        if hi <= 0:
            raise ParseError(raw)
        shown = f"[{float(lo):.4g}, {float(hi):.4g}]"
        if lo <= item.answer <= hi:
            # score = lower/upper, so the reward for a tight bracket is
            # continuous and a 100x "safe" interval is worth almost nothing
            return CORRECT, max(0.0, float(lo / hi)), shown
        return WRONG, 0.0, shown

    given = parse_answer(raw)
    if given is None:
        return SKIP, 0.0, ""
    if is_correct(item, given):
        return CORRECT, 1.0, str(given)
    return WRONG, -1.0, str(given)
