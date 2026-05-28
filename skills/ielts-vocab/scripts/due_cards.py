#!/usr/bin/env python3
"""Print today's due vocab cards as JSON.

By default returns at most 30 cards, oldest-due first, with full card data
so the skill can quiz on them without another disk read.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import VOCAB_CARDS  # noqa: E402
from lib.schemas import VocabCard  # noqa: E402


def load_all_cards() -> list[VocabCard]:
    if not VOCAB_CARDS.exists():
        return []
    out: list[VocabCard] = []
    for line in VOCAB_CARDS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(VocabCard.model_validate_json(line))
        except Exception:
            continue
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="List today's due vocab cards")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()
    cards = load_all_cards()
    due = sorted(
        (c for c in cards if c.due_date <= today),
        key=lambda c: (c.due_date, -c.reps),  # oldest first; new cards last
    )[: args.limit]

    print(json.dumps(
        [c.model_dump(mode="json") for c in due],
        ensure_ascii=False, indent=2,
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
