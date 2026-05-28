#!/usr/bin/env python3
"""Bulk-create vocab cards in ~/.ielts/vocab/cards.jsonl.

Input format (JSON array, via --words-file or stdin):
  [{"word": "...", "definition": "...", "example": "...", "synonyms": [...]}, ...]

Each row becomes a new VocabCard with default SM-2 state
(ef=2.5, interval=0, reps=0, due=today). Duplicates by `word` are skipped
unless --allow-duplicates is given.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import VOCAB_CARDS, ensure_dirs  # noqa: E402
from lib.schemas import VocabCard, VocabSource  # noqa: E402
from lib.snapshots import bump_today  # noqa: E402


def load_existing_words() -> set[str]:
    if not VOCAB_CARDS.exists():
        return set()
    out: set[str] = set()
    for line in VOCAB_CARDS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.add(VocabCard.model_validate_json(line).word.lower())
        except Exception:
            continue
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Add vocab cards")
    p.add_argument("--source", choices=["essay", "reading", "listening", "manual"],
                   required=True)
    p.add_argument("--source-ref", default="", help="e.g. essay-20260528-001")
    p.add_argument("--words-file", required=True,
                   help="Path to JSON file or '-' for stdin")
    p.add_argument("--allow-duplicates", action="store_true")
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()

    if args.words_file == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(args.words_file).read_text(encoding="utf-8")

    try:
        rows = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"ERROR: input is not valid JSON: {e}", file=sys.stderr)
        return 2
    if not isinstance(rows, list):
        print("ERROR: input must be a JSON array", file=sys.stderr)
        return 2

    existing = set() if args.allow_duplicates else load_existing_words()

    cards: list[VocabCard] = []
    skipped: list[str] = []
    for row in rows:
        word = (row.get("word") or "").strip()
        if not word:
            continue
        if word.lower() in existing:
            skipped.append(word)
            continue
        card = VocabCard(
            id=uuid.uuid4().hex[:12],
            word=word,
            definition=(row.get("definition") or "").strip(),
            example=(row.get("example") or "").strip(),
            synonyms=[s.strip() for s in row.get("synonyms", []) if s.strip()],
            source=args.source,  # type: ignore[arg-type]
            source_ref=args.source_ref,
            due_date=today,
        )
        cards.append(card)
        existing.add(word.lower())

    ensure_dirs()
    with VOCAB_CARDS.open("a", encoding="utf-8") as f:
        for c in cards:
            f.write(c.model_dump_json() + "\n")

    snap = bump_today(today)
    print(f"added:    {len(cards)}")
    if skipped:
        print(f"skipped:  {len(skipped)} (duplicates) — {skipped[:5]}...")
    print(f"snapshot: {snap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
