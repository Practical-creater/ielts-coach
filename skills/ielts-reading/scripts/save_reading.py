#!/usr/bin/env python3
"""Archive one reading-analysis session into ~/.ielts/."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.errors import append_events, is_valid_tag  # noqa: E402
from lib.paths import READING_DIR, ensure_dirs  # noqa: E402
from lib.schemas import (  # noqa: E402
    ErrorEvent, ReadingSession, SynonymPair, WrongQuestion,
)
from lib.snapshots import bump_today  # noqa: E402
from lib.synonyms import append_pairs, parse_pair_spec  # noqa: E402


def next_session_id(today: date) -> tuple[str, Path]:
    ensure_dirs()
    stem = today.isoformat()
    existing = sorted(READING_DIR.glob(f"{stem}_passage-*.json"))
    n = len(existing) + 1
    if existing:
        last = existing[-1].stem
        try:
            n = int(last.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    sid = f"reading-{today.strftime('%Y%m%d')}-{n:03d}"
    return sid, READING_DIR / f"{stem}_passage-{n:03d}.json"


def main() -> int:
    p = argparse.ArgumentParser(description="Archive a reading session")
    p.add_argument("--passage-title", required=True)
    p.add_argument("--module", choices=["Academic", "General Training"], default="Academic")
    p.add_argument("--total", type=int, required=True)
    p.add_argument("--correct", type=int, required=True)
    p.add_argument("--wrong-questions", default="[]",
                   help="JSON array of {qid, question_type, user_answer, correct_answer, error_tag}")
    p.add_argument("--synonyms", default="",
                   help="Pairs like 'significant→substantial;decline→deteriorate'")
    p.add_argument("--estimated-band", type=float, default=None)
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()
    sid, out_path = next_session_id(today)

    # Parse wrong questions
    try:
        wrong_raw = json.loads(args.wrong_questions)
    except json.JSONDecodeError as e:
        print(f"ERROR: --wrong-questions must be valid JSON: {e}", file=sys.stderr)
        return 2
    if not isinstance(wrong_raw, list):
        print("ERROR: --wrong-questions must be a JSON array", file=sys.stderr)
        return 2

    wrong: list[WrongQuestion] = []
    for w in wrong_raw:
        try:
            wrong.append(WrongQuestion.model_validate(w))
        except Exception as e:  # noqa: BLE001
            print(f"ERROR: invalid wrong question {w}: {e}", file=sys.stderr)
            return 2
        if not is_valid_tag(w["error_tag"], "reading"):
            print(
                f"ERROR: unknown reading tag '{w['error_tag']}'. "
                "See references/common_errors_tags.json.",
                file=sys.stderr,
            )
            return 2

    pairs = parse_pair_spec(args.synonyms)
    pair_models = [SynonymPair(source=p.source, target=p.target) for p in pairs]

    error_types = dict(Counter(w.error_tag for w in wrong))

    session = ReadingSession(
        session_id=sid,
        date=today,
        passage_title=args.passage_title,
        module=args.module,  # type: ignore[arg-type]
        total_questions=args.total,
        correct_count=args.correct,
        wrong_questions=wrong,
        synonyms_extracted=pair_models,
        error_types=error_types,
        estimated_band=args.estimated_band,
    )

    ensure_dirs()
    out_path.write_text(session.model_dump_json(indent=2), encoding="utf-8")

    # Push to event streams
    events = [
        ErrorEvent(
            date=today, subject="reading", tag=w.error_tag,
            evidence=f"{w.qid}: {w.user_answer} vs {w.correct_answer}",
            source_id=sid,
        )
        for w in wrong
    ]
    n_err = append_events(events) if events else 0
    n_syn = append_pairs(pairs, subject="reading", seen_date=today) if pairs else 0
    snap_path = bump_today(today)

    print(f"session_id: {sid}")
    print(f"saved:      {out_path}")
    print(f"score:      {args.correct}/{args.total}")
    print(f"errors:     +{n_err}")
    print(f"synonyms:   +{n_syn}")
    print(f"snapshot:   {snap_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
