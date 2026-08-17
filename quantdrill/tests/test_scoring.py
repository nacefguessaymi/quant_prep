"""Scoring, parsing, and the write/read round trip.

The scoring rules are the whole behavioural contract of the tool: skip is
worth zero, wrong is worth −1, and an item never reached is not a skip.
Getting that wrong would quietly train the opposite policy from the one
the assessment rewards, so it gets tested directly.
"""

from __future__ import annotations

import json
from fractions import Fraction as F
from pathlib import Path

import pytest

from quantdrill import store
from quantdrill.items import (
    Item,
    ParseError,
    correct_letter,
    grade,
    is_correct,
    parse_answer,
)
from quantdrill.runner import CORRECT, SKIP, WRONG, Attempt, Session

# ------------------------------------------------------------- parsing


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("42", F(42)),
        ("-9", F(-9)),
        ("3/8", F(3, 8)),
        ("0.375", F(3, 8)),
        (".143", F(143, 1000)),
        ("1,000", F(1000)),
        ("  17  ", F(17)),
        ("30%", F(30)),
        ("4:1", F(4)),
    ],
)
def test_parse_accepts_every_natural_typing(raw: str, expected: F) -> None:
    assert parse_answer(raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "\t"])
def test_blank_is_a_skip_not_a_zero(raw: str) -> None:
    """A skip must be distinguishable from answering zero, or the -1
    penalty lands on items that were deliberately abandoned."""
    assert parse_answer(raw) is None
    assert parse_answer("0") == F(0)


@pytest.mark.parametrize("raw", ["abc", "3//8", "?", "1/0"])
def test_garbage_raises_rather_than_scoring_wrong(raw: str) -> None:
    with pytest.raises(ParseError):
        parse_answer(raw)


def test_three_dp_tolerance_accepts_rounded_and_exact() -> None:
    item = Item("frac_to_dec", "1/7 as a decimal (3 dp)", F(1, 7), tol=F(1, 1000))
    assert is_correct(item, F("0.143"))
    assert is_correct(item, F(1, 7))
    assert not is_correct(item, F("0.14"))


def test_exact_items_reject_near_misses() -> None:
    item = Item("mult_2x1", "37 × 8", F(296))
    assert is_correct(item, F(296))
    assert not is_correct(item, F(295))


# ------------------------------------------------------------- scoring


_POINTS = {CORRECT: 1.0, WRONG: -1.0, SKIP: 0.0}


def _session(verdicts: list[str], planned: int = 10) -> Session:
    s = Session(
        drill="80in8",
        minutes=8.0,
        planned=planned,
        seed=1,
        started="2026-08-16T12:00:00+00:00",
    )
    s.attempts = [
        Attempt(
            "mult_2x1",
            "37 × 8",
            "296",
            "296" if v == CORRECT else "",
            v,
            3.0,
            _POINTS[v],
        )
        for v in verdicts
    ]
    return s


def test_score_is_correct_minus_wrong() -> None:
    s = _session([CORRECT] * 6 + [WRONG] * 2 + [SKIP] * 2)
    assert (s.n_correct, s.n_wrong, s.n_skip) == (6, 2, 2)
    assert s.score == 4
    assert s.attempted == 8
    assert s.accuracy == pytest.approx(0.75)


def test_skipping_is_free_and_guessing_is_not() -> None:
    """The whole scoring policy in one assertion: ten skips beat ten
    wrong answers by twenty points, which is why 'answer or skip' is the
    correct instruction and 'guess to fill' is not."""
    assert _session([SKIP] * 10).score == 0
    assert _session([WRONG] * 10).score == -10


def test_unseen_items_are_not_skips() -> None:
    s = _session([CORRECT] * 3, planned=80)
    assert s.n_skip == 0
    assert s.n_unseen == 77
    assert s.score == 3


def test_accuracy_is_none_when_nothing_attempted() -> None:
    assert _session([SKIP] * 4).accuracy is None


# --------------------------------------------------------- persistence


def test_round_trip_preserves_grain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(store, "HOME", tmp_path)
    monkeypatch.setattr(store, "ATTEMPTS", tmp_path / "attempts.jsonl")
    monkeypatch.setattr(store, "SESSIONS", tmp_path / "sessions.jsonl")

    s = _session([CORRECT, WRONG, SKIP], planned=80)
    store.write_session(s.to_summary(), s.to_attempt_rows())

    sessions = store.read_lines(store.SESSIONS)
    attempts = store.read_lines(store.ATTEMPTS)
    assert len(sessions) == 1
    assert len(attempts) == 3
    assert sessions[0]["score"] == 0
    assert sessions[0]["unseen"] == 77
    assert [a["idx"] for a in attempts] == [1, 2, 3]
    assert all(a["session_id"] == s.session_id for a in attempts)


def test_corrupt_line_does_not_kill_the_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A half-written line from a Ctrl-C mid-append must not make the
    whole history unreadable."""
    log = tmp_path / "sessions.jsonl"
    log.write_text(
        json.dumps({"score": 1}) + "\n{ broken\n" + json.dumps({"score": 2}) + "\n"
    )
    monkeypatch.setattr(store, "SESSIONS", log)
    assert [r["score"] for r in store.read_lines(log)] == [1, 2]


def test_appends_accumulate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "HOME", tmp_path)
    monkeypatch.setattr(store, "ATTEMPTS", tmp_path / "attempts.jsonl")
    monkeypatch.setattr(store, "SESSIONS", tmp_path / "sessions.jsonl")
    for _ in range(3):
        s = _session([CORRECT, CORRECT])
        store.write_session(s.to_summary(), s.to_attempt_rows())
    assert len(store.read_lines(store.SESSIONS)) == 3
    assert len(store.read_lines(store.ATTEMPTS)) == 6


# ------------------------------------------- interval scoring (new modules)


@pytest.mark.parametrize(
    ("lo", "hi", "expected"),
    [
        (90, 110, F(90, 110)),  # tight bracket, most of a point
        (50, 200, F(50, 200)),  # 4x wide, quarter of a point
        (1, 10_000, F(1, 10_000)),  # "safe" and worth nothing
        (100, 100, F(1)),  # exact, full point
    ],
)
def test_interval_pays_lower_over_upper(lo: int, hi: int, expected: F) -> None:
    """The scoring rule is the whole strategy: a wide bracket that contains
    the answer is barely better than a miss, which is why the optimum is a
    ~2x window and a hit rate well under 100%."""
    item = Item("iv_x", "value  [lower upper]", F(100), kind="interval")
    verdict, points, _shown = grade(item, f"{lo} {hi}")
    assert verdict == "correct"
    assert points == pytest.approx(float(expected))


def test_interval_miss_is_zero_not_negative() -> None:
    item = Item("iv_x", "value  [lower upper]", F(100), kind="interval")
    verdict, points, _ = grade(item, "200 300")
    assert (verdict, points) == ("wrong", 0.0)


def test_interval_accepts_a_flipped_pair() -> None:
    """Typing the bounds backwards under time pressure should not be scored
    as a miss when the intent is unambiguous."""
    item = Item("iv_x", "value  [lower upper]", F(100), kind="interval")
    assert grade(item, "110 90")[0] == "correct"


def test_choice_grades_the_closest_option_not_the_exact_value() -> None:
    """Beat the Odds asks for the nearest option, so 6.4 must grade to the
    '6' option rather than being marked wrong for not being exact."""
    item = Item(
        "bt_x", "expected steps", F(32, 5), kind="choice", choices=("3", "6", "9", "12")
    )
    assert correct_letter(item) == "B"
    assert grade(item, "b")[:2] == ("correct", 1.0)
    assert grade(item, "c")[:2] == ("wrong", -1.0)


def test_rank_requires_the_same_letters() -> None:
    item = Item(
        "lk_x", "rank", F(0), kind="rank", choices=("A", "B", "C"), answer_text="CAB"
    )
    assert grade(item, "cab")[:2] == ("correct", 1.0)
    assert grade(item, "C > A > B")[:2] == ("correct", 1.0)
    assert grade(item, "abc")[:2] == ("wrong", -1.0)
    with pytest.raises(ParseError):
        grade(item, "AB")
