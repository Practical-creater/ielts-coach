#!/usr/bin/env python3
"""Read all of ~/.ielts/ and print a single diagnostic JSON.

This is the input to the AI step that drafts a study plan — it deliberately
flattens the data into a small, predictable shape so the model doesn't have to
do any data wrangling.

Outputs `"insufficient_data": true` when there isn't enough signal to plan
against; the skill should bail to a "go practice more first" message.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.errors import read_all_events  # noqa: E402
from lib.paths import (  # noqa: E402
    CONFIG_FILE, LISTENING_DIR, READING_DIR, SPEAKING_DIR,
    SPEAKING_EXPRESSIONS, VOCAB_CARDS, WRITING_DIR,
)
from lib.schemas import (  # noqa: E402
    IeltsConfig, ListeningSession, ReadingSession, SpeakingSession, VocabCard,
)
from lib.snapshots import _parse_essay_frontmatter  # noqa: E402


def _load_config() -> IeltsConfig | None:
    if not CONFIG_FILE.exists():
        return None
    try:
        return IeltsConfig.model_validate_json(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def _essays():
    out = []
    if not WRITING_DIR.exists():
        return out
    for f in sorted(WRITING_DIR.glob("*.md")):
        meta = _parse_essay_frontmatter(f)
        if meta is not None:
            out.append(meta)
    return out


def _json_sessions(directory: Path, model):
    if not directory.exists():
        return []
    out = []
    for f in sorted(directory.glob("*.json")):
        try:
            out.append(model.model_validate_json(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _vocab_cards():
    if not VOCAB_CARDS.exists():
        return []
    out = []
    for line in VOCAB_CARDS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(VocabCard.model_validate_json(line))
        except Exception:
            continue
    return out


def _estimated_band(cfg: IeltsConfig | None,
                    writing_overall: float | None,
                    reading_acc: float | None,
                    listening_acc: float | None) -> float | None:
    """Very rough overall estimate — use latest data where present, fall back to config."""
    if cfg is None:
        return None

    def acc_to_band(acc: float) -> float:
        # Coarse Academic Reading/Listening band lookup
        thresholds = [
            (0.95, 9.0), (0.90, 8.5), (0.85, 8.0), (0.80, 7.5),
            (0.73, 7.0), (0.65, 6.5), (0.55, 6.0), (0.45, 5.5),
        ]
        for t, b in thresholds:
            if acc >= t:
                return b
        return 5.0

    w = writing_overall if writing_overall is not None else cfg.current_levels.get("W")
    r = acc_to_band(reading_acc) if reading_acc is not None else cfg.current_levels.get("R")
    l = acc_to_band(listening_acc) if listening_acc is not None else cfg.current_levels.get("L")
    s = cfg.current_levels.get("S")
    bands = [b for b in (w, r, l, s) if b is not None]
    if len(bands) < 4:
        return None
    avg = sum(bands) / 4
    # Round to nearest 0.5 with .25/.75 going up (matching IELTS overall rule)
    rounded = round(avg * 2) / 2
    if (avg * 2) % 1 == 0.5:  # exact .25 or .75 → round up
        rounded = (int(avg * 2) + 1) / 2
    return rounded


def main() -> int:
    today = date.today()
    cfg = _load_config()

    essays = _essays()
    readings: list[ReadingSession] = _json_sessions(READING_DIR, ReadingSession)
    listens: list[ListeningSession] = _json_sessions(LISTENING_DIR, ListeningSession)
    speakings: list[SpeakingSession] = _json_sessions(SPEAKING_DIR, SpeakingSession)
    cards = _vocab_cards()

    # Insufficient data check
    insufficient = (len(essays) < 2) or (len(readings) < 1) or (len(listens) < 1)

    # Writing block
    writing: dict = {"essays_total": len(essays)}
    if essays:
        last3 = sorted(essays, key=lambda e: (e.date, e.essay_id))[-3:]
        writing["last_3_avg_overall"] = round(mean(e.band_overall for e in last3), 2)
        writing["last_3_dims"] = {
            "tr": round(mean(e.band_tr for e in last3), 2),
            "cc": round(mean(e.band_cc for e in last3), 2),
            "lr": round(mean(e.band_lr for e in last3), 2),
            "gra": round(mean(e.band_gra for e in last3), 2),
        }
        writing["weakest_dim"] = min(writing["last_3_dims"], key=writing["last_3_dims"].get)
        # 2-week trend: compare last 3 essays to the 3 before them
        if len(essays) >= 6:
            prev3 = sorted(essays, key=lambda e: (e.date, e.essay_id))[-6:-3]
            delta = mean(e.band_overall for e in last3) - mean(e.band_overall for e in prev3)
            writing["trend_2w"] = f"{'+' if delta >= 0 else ''}{round(delta, 2)}"

    # Reading
    reading_block: dict = {"sessions_total": len(readings)}
    if readings:
        last3 = sorted(readings, key=lambda r: (r.date, r.session_id))[-3:]
        accs = [r.correct_count / r.total_questions for r in last3 if r.total_questions]
        if accs:
            reading_block["last_3_accuracy"] = round(mean(accs), 3)
        # Weakest type — aggregate across recent sessions
        type_results: dict[str, list[bool]] = {}
        for r in last3:
            for w in r.wrong_questions:
                type_results.setdefault(w.question_type, []).append(False)
            # Right answers per type aren't stored individually; approximate via
            # total - len(wrong_questions) but lumped per session, so we use the
            # error_types dict counted against total of that type (unknown).
            # Cheap proxy: most-wrong type = weakest.
        wrong_by_type = Counter()
        for r in last3:
            for w in r.wrong_questions:
                wrong_by_type[w.question_type] += 1
        if wrong_by_type:
            worst_type, worst_count = wrong_by_type.most_common(1)[0]
            reading_block["weakest_type"] = worst_type
            reading_block["weakest_count"] = worst_count

    # Listening
    listening_block: dict = {"sessions_total": len(listens)}
    if listens:
        last3 = sorted(listens, key=lambda l: (l.date, l.session_id))[-3:]
        accs = [l.correct_count / l.total_questions for l in last3 if l.total_questions]
        if accs:
            listening_block["last_3_accuracy"] = round(mean(accs), 3)
        wrong_by_type = Counter()
        for l in last3:
            for w in l.wrong_questions:
                wrong_by_type[w.question_type] += 1
        if wrong_by_type:
            worst_type, worst_count = wrong_by_type.most_common(1)[0]
            listening_block["weakest_type"] = worst_type
            listening_block["weakest_count"] = worst_count

    # Speaking
    expr_count = 0
    if SPEAKING_EXPRESSIONS.exists():
        expr_count = sum(
            1 for line in SPEAKING_EXPRESSIONS.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    speaking_block = {
        "sessions_total": len(speakings),
        "expressions_total": expr_count,
    }

    # Vocab
    vocab_block: dict = {"total_cards": len(cards)}
    if cards:
        due_today = sum(1 for c in cards if c.due_date <= today)
        mastered = sum(1 for c in cards if c.reps >= 4 and c.ef >= 2.5)
        # 7-day projection
        proj = []
        for offset in range(7):
            d = today + timedelta(days=offset)
            proj.append(sum(1 for c in cards if c.due_date == d))
        vocab_block.update({
            "due_today": due_today,
            "mastered_pct": round(mastered / len(cards), 2),
            "due_7d": proj,
        })

    # Top error tags
    events = read_all_events()
    top_tags = [
        {"tag": t, "count": c}
        for t, c in Counter(ev.tag for ev in events).most_common(5)
    ]

    # Config + days-to-exam
    config_block: dict = {}
    days_to_exam = None
    if cfg is not None:
        config_block = {
            "target_band": cfg.target_band,
            "exam_date": cfg.exam_date.isoformat() if cfg.exam_date else None,
            "current_levels": cfg.current_levels,
        }
        if cfg.exam_date is not None:
            days_to_exam = (cfg.exam_date - today).days
            config_block["days_to_exam"] = days_to_exam

    est = _estimated_band(
        cfg,
        writing.get("last_3_avg_overall"),
        reading_block.get("last_3_accuracy"),
        listening_block.get("last_3_accuracy"),
    )
    gap = None
    if est is not None and cfg is not None:
        gap = round(cfg.target_band - est, 2)

    out = {
        "today": today.isoformat(),
        "insufficient_data": insufficient,
        "config": config_block,
        "writing": writing,
        "reading": reading_block,
        "listening": listening_block,
        "speaking": speaking_block,
        "vocab": vocab_block,
        "top_5_error_tags": top_tags,
        "current_estimated_band": est,
        "gap_to_target": gap,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
