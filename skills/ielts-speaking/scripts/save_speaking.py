#!/usr/bin/env python3
"""Archive one speaking session into ~/.ielts/.

Writes:
  - ~/.ielts/speaking/YYYY-MM-DD_topic-NNN.json  (SpeakingSession)
  - one row per --expressions entry into expressions.jsonl
  - rebuilt daily snapshot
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

from lib.paths import SPEAKING_DIR, SPEAKING_EXPRESSIONS, ensure_dirs  # noqa: E402
from lib.schemas import SpeakingSession  # noqa: E402
from lib.snapshots import bump_today  # noqa: E402


def next_session_id(today: date) -> tuple[str, Path]:
    ensure_dirs()
    stem = today.isoformat()
    existing = sorted(SPEAKING_DIR.glob(f"{stem}_topic-*.json"))
    n = len(existing) + 1
    if existing:
        last = existing[-1].stem
        try:
            n = int(last.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    sid = f"speaking-{today.strftime('%Y%m%d')}-{n:03d}"
    return sid, SPEAKING_DIR / f"{stem}_topic-{n:03d}.json"


def append_expressions(exprs: list[str], part: str, topic: str, today: date) -> int:
    if not exprs:
        return 0
    ensure_dirs()
    with SPEAKING_EXPRESSIONS.open("a", encoding="utf-8") as f:
        for e in exprs:
            row = {
                "schema_version": 1,
                "date": today.isoformat(),
                "part": part,
                "topic": topic,
                "expression": e,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(exprs)


def main() -> int:
    p = argparse.ArgumentParser(description="Archive a speaking session")
    p.add_argument("--part", choices=["Part 1", "Part 2", "Part 3"], required=True)
    p.add_argument("--topic", required=True)
    p.add_argument("--universal-story", default=None,
                   help="Which of the 5 universal stories was used (travel/person/item/event/media)")
    p.add_argument("--expressions", default="",
                   help="High-value expressions to add to the personal library; pipe-separated")
    p.add_argument("--self-assessed-band", type=float, default=None)
    p.add_argument("--date", default=None)
    args = p.parse_args()

    today = date.fromisoformat(args.date) if args.date else date.today()
    sid, out_path = next_session_id(today)

    exprs = [e.strip() for e in args.expressions.split("|") if e.strip()]

    session = SpeakingSession(
        session_id=sid,
        date=today,
        part=args.part,  # type: ignore[arg-type]
        topic=args.topic,
        universal_story_used=args.universal_story,
        expressions=exprs,
        self_assessed_band=args.self_assessed_band,
    )

    ensure_dirs()
    out_path.write_text(session.model_dump_json(indent=2), encoding="utf-8")
    n_exp = append_expressions(exprs, args.part, args.topic, today)
    snap_path = bump_today(today)

    print(f"session_id:  {sid}")
    print(f"saved:       {out_path}")
    print(f"expressions: +{n_exp}")
    print(f"snapshot:    {snap_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
