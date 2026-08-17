"""Pydantic models for the persisted log.

Deliberately *not* used on the write path. Writes happen mid-drill with
stdlib json, so nothing in the six-second loop can fail on a validation
error or a missing dependency. Validation runs on read, where a corrupt
row is worth catching and where being slow costs nothing.

Frozen and ``extra="forbid"`` so a schema drift shows up as an explicit
failure rather than silently dropping a column in the polars frame.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["correct", "wrong", "skip"]

_STRICT = ConfigDict(frozen=True, extra="forbid")


class AttemptRecord(BaseModel):
    """One answered or skipped item. The grain of all analysis."""

    model_config = _STRICT

    session_id: str
    started: str
    drill: str
    idx: int = Field(ge=1)
    family: str
    prompt: str
    answer: str
    given: str
    verdict: Verdict
    seconds: float = Field(ge=0.0)
    # Intervals pays lower/upper on a hit, so points is not implied by verdict.
    points: float


class SessionRecord(BaseModel):
    """Session-level summary. Counts are stored, not recomputed, so a
    truncated attempts file can never quietly rewrite history."""

    model_config = _STRICT

    session_id: str
    drill: str
    started: str
    minutes: float = Field(gt=0)
    seed: int
    planned: int = Field(ge=1)
    elapsed: float = Field(ge=0.0)
    # Float: Intervals scores continuously (lower/upper on a hit).
    score: float
    correct: int = Field(ge=0)
    wrong: int = Field(ge=0)
    skipped: int = Field(ge=0)
    unseen: int = Field(ge=0)

    @property
    def attempted(self) -> int:
        return self.correct + self.wrong

    @property
    def accuracy(self) -> float | None:
        return self.correct / self.attempted if self.attempted else None
