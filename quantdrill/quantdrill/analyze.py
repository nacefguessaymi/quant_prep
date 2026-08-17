"""Analysis over the attempt log. Polars + pydantic + loguru live here.

This module is imported lazily by the CLI, so `quantdrill 80in8` never
touches it. If the environment is broken you find out while looking at
stats, not thirty seconds before a timed sitting.

The per-attempt grain is what makes this worth a dataframe: "which family
is slow *and* wrong, and is it improving across sessions" is a group_by
over two keys, not a nest of dicts.
"""

from __future__ import annotations

from typing import Final

import polars as pl
from loguru import logger
from pydantic import BaseModel, ValidationError

from . import store
from .schema import AttemptRecord, SessionRecord

ATTEMPT_SCHEMA: Final = {
    "session_id": pl.String,
    "started": pl.String,
    "drill": pl.String,
    "idx": pl.Int64,
    "family": pl.String,
    "prompt": pl.String,
    "answer": pl.String,
    "given": pl.String,
    "verdict": pl.String,
    "seconds": pl.Float64,
    "points": pl.Float64,
}


def _validated(
    rows: list[dict[str, object]], model: type[BaseModel]
) -> list[dict[str, object]]:
    """Drop and log rows that fail the schema rather than poisoning the frame."""
    good: list[dict[str, object]] = []
    for i, row in enumerate(rows, 1):
        try:
            good.append(model.model_validate(row).model_dump())
        except ValidationError as exc:
            logger.warning("row {} failed {} validation: {}", i, model.__name__, exc)
    return good


def attempts(drill: str | None = None) -> pl.DataFrame:
    rows = _validated(store.read_lines(store.ATTEMPTS), AttemptRecord)
    if not rows:
        logger.info("no attempts logged at {}", store.ATTEMPTS)
        return pl.DataFrame(schema=ATTEMPT_SCHEMA)
    df = pl.DataFrame(rows, schema=ATTEMPT_SCHEMA)
    return df.filter(pl.col("drill") == drill) if drill else df


def sessions(drill: str | None = None) -> pl.DataFrame:
    rows = _validated(store.read_lines(store.SESSIONS), SessionRecord)
    if not rows:
        logger.info("no sessions logged at {}", store.SESSIONS)
        return pl.DataFrame()
    df = pl.DataFrame(rows).sort("started")
    return df.filter(pl.col("drill") == drill) if drill else df


# ----------------------------------------------------------------- views

# Read the recorded points rather than re-deriving from the verdict:
# an Intervals hit is worth lower/upper, not a flat +1.
_POINTS = pl.col("points")


def trend(drill: str | None = None, last: int = 20) -> pl.DataFrame:
    """Score history, most recent last, with a rolling mean to see movement."""
    df = sessions(drill)
    if df.is_empty():
        return df
    return (
        df.tail(last)
        .with_columns(
            attempted=pl.col("correct") + pl.col("wrong"),
            when=pl.col("started").str.slice(0, 16),
        )
        .with_columns(
            accuracy=pl.when(pl.col("attempted") > 0)
            .then(pl.col("correct") / pl.col("attempted"))
            .otherwise(None),
            roll3=pl.col("score").rolling_mean(window_size=3, min_samples=1),
        )
        .select(
            "when",
            "drill",
            "score",
            "roll3",
            "correct",
            "wrong",
            "skipped",
            "unseen",
            "accuracy",
        )
    )


def family_report(drill: str | None = None, min_n: int = 3) -> pl.DataFrame:
    """Per-family net points and latency, worst first.

    Sorted by net points per item, then by median seconds descending — so
    the top row is the family that is both losing points and eating clock.
    """
    df = attempts(drill)
    if df.is_empty():
        return df
    return (
        df.group_by("family")
        .agg(
            n=pl.len(),
            ok=(pl.col("verdict") == "correct").sum(),
            wrong=(pl.col("verdict") == "wrong").sum(),
            skip=(pl.col("verdict") == "skip").sum(),
            med_s=pl.col("seconds").median().round(1),
            p90_s=pl.col("seconds").quantile(0.9).round(1),
            net=_POINTS.sum(),
        )
        .filter(pl.col("n") >= min_n)
        .with_columns(net_per_item=(pl.col("net") / pl.col("n")).round(2))
        .sort(["net_per_item", "med_s"], descending=[False, True])
    )


def latency_by_session(drill: str = "80in8") -> pl.DataFrame:
    """Median seconds per item per sitting — the number that must fall."""
    df = attempts(drill)
    if df.is_empty():
        return df
    return (
        df.group_by("session_id", "started")
        .agg(
            items=pl.len(),
            med_s=pl.col("seconds").median().round(2),
            p90_s=pl.col("seconds").quantile(0.9).round(2),
            net=_POINTS.sum(),
        )
        .sort("started")
        .select("started", "items", "med_s", "p90_s", "net")
    )


def recall_gaps(threshold: float = 2.0) -> pl.DataFrame:
    """Table-family items answered correctly but too slowly.

    A correct answer over the threshold is still a failure: it means the
    fact is being computed rather than recalled, and at six seconds an
    item that is the whole margin. Nothing else in the tool surfaces this,
    because a raw score cannot see it.
    """
    df = attempts()
    if df.is_empty():
        return df
    return (
        df.filter(
            pl.col("family").str.starts_with("tbl_")
            | pl.col("family").is_in(["frac_to_dec", "square"])
        )
        .filter((pl.col("verdict") == "correct") & (pl.col("seconds") > threshold))
        .group_by("family", "prompt")
        .agg(hits=pl.len(), med_s=pl.col("seconds").median().round(1))
        .sort(["hits", "med_s"], descending=True)
    )


def summary(drill: str | None = None, last: int = 20) -> None:
    """Print everything worth looking at between sittings."""
    with pl.Config(
        tbl_rows=30, tbl_hide_dataframe_shape=True, tbl_formatting="ASCII_MARKDOWN"
    ):
        t = trend(drill, last)
        if t.is_empty():
            print("No sessions logged yet.")
            return
        print("\n== score trend ==")
        print(t)

        fam = family_report(drill)
        if not fam.is_empty():
            print("\n== families, worst first ==")
            print(fam.head(12))

        lat = latency_by_session()
        if not lat.is_empty():
            print("\n== 80in8 latency per sitting ==")
            print(lat)

        gaps = recall_gaps()
        if not gaps.is_empty():
            print("\n== still computing, not recalling ==")
            print(gaps.head(15))
    print()
