#!/usr/bin/env python3
"""Archive one listening session into ~/.ielts/."""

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
from lib.paths import LISTENING_DIR, ensure_dirs  # noqa: E402
from lib.schemas import ErrorEvent, ListeningSession, ListeningWrongQuestion  # noqa: E402
from lib.snapshots import bump_today  # noqa: E402


def next_session_id(today: date) -> tuple[str, Path]:
    ensure_dirs()
    stem = today.isoformat()
    existing = sorted(LISTENING_DIR.glob(f"{stem}_set-*.json"))
    n = len(existing) + 1
    if existing:
        last = existing[-1].stem
        try:
            n = int(last.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    sid = f"listening-{today.strftime('%Y%m%d')}-{n:03d}"
    return sid, LISTENING_DIR / f"{stem}_set-{n:03d}.json"


def main() -> int:
    p = argparse.ArgumentParser(description="Archive a listening session")
    p.add_argument("--title", required=True)
    p.add_argument("--section", default=None,
                   choices=["Section 1", "Section 2", "Section 3", "Section 4"])
    p.add_argument("--total", type=int, required=True)
    p.add_argument("--correct", type=int, required=True)
    p.add_argument("--wrong-questions", default="[]")
    p.add_argument("--estimated-band", type=float, default=None)
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()
    sid, out_path = next_session_id(today)

    try:
        wrong_raw = json.loads(args.wrong_questions)
    except json.JSONDecodeError as e:
        print(f"ERROR: --wrong-questions must be valid JSON: {e}", file=sys.stderr)
        return 2

    wrong: list[ListeningWrongQuestion] = []
    for w in wrong_raw:
        try:
            wrong.append(ListeningWrongQuestion.model_validate(w))
        except Exception as e:  # noqa: BLE001
            print(f"ERROR: invalid wrong question {w}: {e}", file=sys.stderr)
            return 2
        if not is_valid_tag(w["error_tag"], "listening"):
            print(
                f"ERROR: unknown listening tag '{w['error_tag']}'. "
                "See references/common_errors_tags.json.",
                file=sys.stderr,
            )
            return 2

    error_types = dict(Counter(w.error_tag for w in wrong))

    session = ListeningSession(
        session_id=sid,
        date=today,
        title=args.title,
        section=args.section,  # type: ignore[arg-type]
        total_questions=args.total,
        correct_count=args.correct,
        wrong_questions=wrong,
        error_types=error_types,
        estimated_band=args.estimated_band,
    )

    ensure_dirs()
    out_path.write_text(session.model_dump_json(indent=2), encoding="utf-8")

    events = [
        ErrorEvent(
            date=today, subject="listening", tag=w.error_tag,
            evidence=f"{w.qid}: {w.user_answer} vs {w.correct_answer}",
            source_id=sid,
        )
        for w in wrong
    ]
    n_err = append_events(events) if events else 0
    snap_path = bump_today(today)

    print(f"session_id: {sid}")
    print(f"saved:      {out_path}")
    print(f"score:      {args.correct}/{args.total}")
    print(f"errors:     +{n_err}")
    print(f"snapshot:   {snap_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
