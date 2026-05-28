#!/usr/bin/env python3
"""Apply one SM-2 update to a vocab card.

Reads cards.jsonl, mutates the matching row in place (atomic rewrite), and
appends a VocabReview row to reviews.jsonl. Refreshes today's snapshot.

Why rewrite the whole file instead of appending? Because we need a single
canonical "current state" view of each card — appending mutations would force
every reader to fold the stream. Card counts are small (low thousands at the
upper end), so a full rewrite is cheap.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import VOCAB_CARDS, VOCAB_REVIEWS, ensure_dirs  # noqa: E402
from lib.schemas import VocabCard, VocabReview  # noqa: E402
from lib.sm2 import update as sm2_update  # noqa: E402
from lib.snapshots import bump_today  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Apply SM-2 to one card")
    p.add_argument("--card-id", required=True)
    p.add_argument("--quality", type=int, required=True, choices=[0, 1, 2, 3, 4, 5])
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()
    ensure_dirs()

    if not VOCAB_CARDS.exists():
        print("ERROR: no cards file at " + str(VOCAB_CARDS), file=sys.stderr)
        return 1

    cards: list[VocabCard] = []
    target: VocabCard | None = None
    for line in VOCAB_CARDS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            c = VocabCard.model_validate_json(line)
        except Exception as e:  # noqa: BLE001
            print(f"WARNING: skipping malformed card: {e}", file=sys.stderr)
            continue
        if c.id == args.card_id:
            target = c
        cards.append(c)

    if target is None:
        print(f"ERROR: card id '{args.card_id}' not found", file=sys.stderr)
        return 1

    result = sm2_update(
        ef=target.ef, interval=target.interval, reps=target.reps,
        quality=args.quality, today=today,
    )

    review = VocabReview(
        card_id=target.id,
        reviewed_at=today,
        quality=args.quality,
        ef_before=target.ef,
        ef_after=result.ef,
        interval_before=target.interval,
        interval_after=result.interval,
    )

    # Mutate the card in place
    target.ef = result.ef
    target.interval = result.interval
    target.reps = result.reps
    target.due_date = result.due_date
    target.last_reviewed = today

    # Atomic rewrite
    tmp = VOCAB_CARDS.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for c in cards:
            f.write(c.model_dump_json() + "\n")
    tmp.replace(VOCAB_CARDS)

    with VOCAB_REVIEWS.open("a", encoding="utf-8") as f:
        f.write(review.model_dump_json() + "\n")

    snap = bump_today(today)
    print(f"card:      {target.word}")
    print(f"quality:   {args.quality}")
    print(f"ef:        {review.ef_before} → {result.ef}")
    print(f"interval:  {review.interval_before}d → {result.interval}d")
    print(f"due:       {result.due_date}")
    print(f"snapshot:  {snap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
