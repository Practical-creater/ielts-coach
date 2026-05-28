"""Daily rollup writer for ~/.ielts/snapshots/daily/YYYY-MM-DD.json.

Each call to bump_today() rebuilds today's snapshot from scratch by scanning
the source files. Cheap as long as the dataset stays small (hundreds of files);
if it grows, swap to an incremental rollup keyed off a watermark file.

The snapshot is what the dashboard's TrendChart and TopBar read — keep the
shape stable, governed by DailySnapshot in schemas.py.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date as Date
from pathlib import Path

from .paths import (
    LISTENING_DIR, READING_DIR, SNAPSHOTS_DIR, SPEAKING_DIR,
    VOCAB_CARDS, VOCAB_REVIEWS, WRITING_DIR, ensure_dirs,
)
from .schemas import (
    DailySnapshot, EssayMeta, ListeningSession, ReadingSession,
    SpeakingSession, VocabCard, VocabReview,
)

FRONTMATTER_FENCE = "---"


def _parse_essay_frontmatter(path: Path) -> EssayMeta | None:
    """Extract YAML frontmatter from an essay markdown file. Returns None if absent."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.startswith(FRONTMATTER_FENCE):
        return None
    parts = text.split(FRONTMATTER_FENCE, 2)
    if len(parts) < 3:
        return None
    fm = parts[1].strip()

    # Avoid a hard yaml dependency: hand-parse the small flat schema we write.
    # (save_essay.py always emits a known shape.) Fall back to None on anything
    # we don't recognize so the snapshot still runs.
    data: dict = {}
    for line in fm.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            data[key] = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()] if inner else []
        elif val.startswith('"') and val.endswith('"'):
            data[key] = val[1:-1]
        elif val.startswith("'") and val.endswith("'"):
            data[key] = val[1:-1]
        elif val.lower() in ("true", "false"):
            data[key] = val.lower() == "true"
        else:
            try:
                if "." in val:
                    data[key] = float(val)
                else:
                    data[key] = int(val)
            except ValueError:
                data[key] = val
    try:
        return EssayMeta.model_validate(data)
    except Exception:
        return None


def _read_jsonl(path: Path, model) -> list:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(model.model_validate_json(line))
        except Exception:
            continue
    return out


def _read_json_files(directory: Path, model) -> list:
    if not directory.exists():
        return []
    out = []
    for f in sorted(directory.glob("*.json")):
        try:
            out.append(model.model_validate_json(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def build_snapshot(today: Date) -> DailySnapshot:
    """Compute today's rollup. Always reads current state — safe to call repeatedly."""
    snap = DailySnapshot(date=today)

    # Writing — markdown files with frontmatter
    essays: list[EssayMeta] = []
    if WRITING_DIR.exists():
        for f in sorted(WRITING_DIR.glob("*.md")):
            meta = _parse_essay_frontmatter(f)
            if meta is not None:
                essays.append(meta)
    today_essays = [e for e in essays if e.date == today]
    snap.writing_essays_today = len(today_essays)
    if essays:
        latest = max(essays, key=lambda e: (e.date, e.essay_id))
        snap.writing_latest_overall = latest.band_overall
        snap.writing_latest_tr = latest.band_tr
        snap.writing_latest_cc = latest.band_cc
        snap.writing_latest_lr = latest.band_lr
        snap.writing_latest_gra = latest.band_gra

    # Reading
    readings: list[ReadingSession] = _read_json_files(READING_DIR, ReadingSession)
    today_reads = [r for r in readings if r.date == today]
    snap.reading_sessions_today = len(today_reads)
    if readings:
        latest_read = max(readings, key=lambda r: (r.date, r.session_id))
        if latest_read.total_questions:
            snap.reading_latest_accuracy = round(
                latest_read.correct_count / latest_read.total_questions, 3
            )

    # Listening
    listens: list[ListeningSession] = _read_json_files(LISTENING_DIR, ListeningSession)
    today_listens = [l for l in listens if l.date == today]
    snap.listening_sessions_today = len(today_listens)
    if listens:
        latest_lst = max(listens, key=lambda l: (l.date, l.session_id))
        if latest_lst.total_questions:
            snap.listening_latest_accuracy = round(
                latest_lst.correct_count / latest_lst.total_questions, 3
            )

    # Speaking
    speakings: list[SpeakingSession] = _read_json_files(SPEAKING_DIR, SpeakingSession)
    snap.speaking_sessions_today = sum(1 for s in speakings if s.date == today)

    # Vocab
    cards: list[VocabCard] = _read_jsonl(VOCAB_CARDS, VocabCard)
    snap.vocab_total = len(cards)
    snap.vocab_due_today = sum(1 for c in cards if c.due_date <= today)
    reviews: list[VocabReview] = _read_jsonl(VOCAB_REVIEWS, VocabReview)
    snap.vocab_reviewed_today = sum(1 for r in reviews if r.reviewed_at == today)

    # Error tags this week — pull from error stream
    from .errors import read_all_events  # local import: avoid cycle at module load
    events = read_all_events()
    from datetime import timedelta
    week_ago = today - timedelta(days=7)
    snap.error_tag_counts = dict(
        Counter(ev.tag for ev in events if ev.date >= week_ago)
    )

    return snap


def write_snapshot(snap: DailySnapshot) -> Path:
    ensure_dirs()
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    path = SNAPSHOTS_DIR / f"{snap.date.isoformat()}.json"
    path.write_text(snap.model_dump_json(indent=2), encoding="utf-8")
    return path


def bump_today(today: Date | None = None) -> Path:
    """Rebuild today's snapshot and write it. Returns the file path."""
    if today is None:
        from datetime import date
        today = date.today()
    snap = build_snapshot(today)
    return write_snapshot(snap)


def load_recent(n: int = 30) -> list[DailySnapshot]:
    """Most-recent N daily snapshots, oldest-first."""
    if not SNAPSHOTS_DIR.exists():
        return []
    files = sorted(SNAPSHOTS_DIR.glob("*.json"))[-n:]
    out: list[DailySnapshot] = []
    for f in files:
        try:
            out.append(DailySnapshot.model_validate_json(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out
