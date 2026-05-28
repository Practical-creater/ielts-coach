"""SuperMemo-2 spaced-repetition algorithm.

Reference: https://en.wikipedia.org/wiki/SuperMemo#Description_of_SM-2_algorithm

Quality scale (0–5):
  5 — perfect recall
  4 — correct with hesitation
  3 — correct with difficulty (last "pass")
  2 — incorrect, felt familiar
  1 — incorrect, vague memory
  0 — total blackout

A quality < 3 resets the rep count and the next interval to 1 day; ef is still
adjusted (and floored at 1.3). On a pass (q >= 3) the interval grows:
  reps=1 → 1 day, reps=2 → 6 days, reps>=3 → prev_interval * ef (rounded).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date as Date, timedelta

MIN_EF = 1.3
DEFAULT_EF = 2.5


@dataclass
class SM2Result:
    ef: float
    interval: int
    reps: int
    due_date: Date


def update(
    *,
    ef: float,
    interval: int,
    reps: int,
    quality: int,
    today: Date,
) -> SM2Result:
    """Apply one SM-2 step. Pure function — no I/O."""
    if not 0 <= quality <= 5:
        raise ValueError(f"quality must be 0..5, got {quality}")
    if ef < MIN_EF:
        ef = MIN_EF

    # EF adjustment runs on every review, pass or fail.
    new_ef = ef + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ef = max(MIN_EF, new_ef)

    if quality < 3:
        # Failure: restart the schedule, keep the (lowered) EF.
        new_reps = 0
        new_interval = 1
    else:
        new_reps = reps + 1
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = max(1, round(interval * new_ef))

    new_due = today + timedelta(days=new_interval)
    return SM2Result(
        ef=round(new_ef, 4),
        interval=new_interval,
        reps=new_reps,
        due_date=new_due,
    )
