"""Single source of truth for the /ielts-status one-liner.

Format (emoji + compact info):
  📚 IELTS · D-21 · 🎯7.5 · W6.5↑0.3 R6.5 L6.0↓ S6.0 · 今日: 听力精听 + 30词 · 待复习 28

Inputs: latest daily snapshot + vocab/cards.jsonl + config.json.
Output: a single line (no trailing newline) usable by /ielts status,
the `ielts-status` shell command, and `python3 -m lib.status`.
"""

from __future__ import annotations

import json
from datetime import date as Date, timedelta
from pathlib import Path

from .paths import CONFIG_FILE, SNAPSHOTS_DIR, VOCAB_CARDS
from .schemas import DailySnapshot, IeltsConfig, VocabCard


def _load_config() -> IeltsConfig | None:
    if not CONFIG_FILE.exists():
        return None
    try:
        return IeltsConfig.model_validate_json(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def _load_latest_snapshot() -> DailySnapshot | None:
    if not SNAPSHOTS_DIR.exists():
        return None
    files = sorted(SNAPSHOTS_DIR.glob("*.json"))
    if not files:
        return None
    try:
        return DailySnapshot.model_validate_json(files[-1].read_text(encoding="utf-8"))
    except Exception:
        return None


def _load_prev_snapshot(latest: DailySnapshot) -> DailySnapshot | None:
    """Snapshot from up to 14 days before `latest`, for trend arrows."""
    if not SNAPSHOTS_DIR.exists():
        return None
    files = sorted(SNAPSHOTS_DIR.glob("*.json"))
    # All files older than latest
    older = [f for f in files if f.stem < latest.date.isoformat()]
    if not older:
        return None
    # Pick the most-recent older snapshot
    try:
        return DailySnapshot.model_validate_json(older[-1].read_text(encoding="utf-8"))
    except Exception:
        return None


def _due_today(today: Date) -> int:
    if not VOCAB_CARDS.exists():
        return 0
    count = 0
    for line in VOCAB_CARDS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            card = VocabCard.model_validate_json(line)
            if card.due_date <= today:
                count += 1
        except Exception:
            continue
    return count


def _arrow(current: float | None, previous: float | None) -> str:
    """Up/down/flat arrow comparing two band scores. Empty if either missing."""
    if current is None or previous is None:
        return ""
    delta = current - previous
    if delta > 0.05:
        return "↑"
    if delta < -0.05:
        return "↓"
    return ""


def _today_recommendation(
    cfg: IeltsConfig | None, snap: DailySnapshot | None, due: int
) -> str:
    """Heuristic next-action suggestion. Cheap rule of thumb, not a planner."""
    if cfg is None:
        return "运行 /ielts 完成初始化"
    parts: list[str] = []

    # Big gap → focus on that subject
    if snap is not None:
        gaps = {}
        for code, latest in (
            ("听力", snap.listening_latest_accuracy),
            ("阅读", snap.reading_latest_accuracy),
        ):
            if latest is not None and latest < 0.7:
                gaps[code] = latest
        if gaps:
            worst = min(gaps, key=gaps.get)
            parts.append(f"{worst}精听")

    # Always nudge vocab if anything is due
    if due > 0:
        parts.append(f"{min(due, 30)}词")

    if not parts:
        parts.append("1篇 Task 2 批改")

    return " + ".join(parts)


def render(today: Date | None = None) -> str:
    """The single one-line status string."""
    if today is None:
        from datetime import date
        today = date.today()

    cfg = _load_config()
    snap = _load_latest_snapshot()
    prev = _load_prev_snapshot(snap) if snap else None
    due = _due_today(today)

    if cfg is None:
        return "📚 IELTS · 未初始化 · 运行 /ielts 开始"

    # D-X countdown
    if cfg.exam_date is not None:
        days = (cfg.exam_date - today).days
        countdown = f"D-{days}" if days >= 0 else f"D+{-days}"
    else:
        countdown = "D-?"

    target = f"🎯{cfg.target_band:g}"

    # Per-skill bands with optional trend arrows
    def skill_segment(code: str, current: float | None, prev_val: float | None) -> str:
        if current is None:
            # Fall back to user's last self-report from config
            current = cfg.current_levels.get(code[0] if code != "Spk" else "S")  # type: ignore
        if current is None:
            return f"{code}-"
        return f"{code}{current:g}{_arrow(current, prev_val)}"

    w_cur = snap.writing_latest_overall if snap else None
    w_prev = prev.writing_latest_overall if prev else None
    # Reading/Listening: convert accuracy to a rough band proxy via current_levels;
    # we don't fake precision here — just show config band if no fresh number.
    r_cur = cfg.current_levels.get("R")
    l_cur = cfg.current_levels.get("L")
    s_cur = cfg.current_levels.get("S")

    skills = "W" + (f"{w_cur:g}{_arrow(w_cur, w_prev)}" if w_cur is not None else "-")
    if r_cur is not None:
        skills += f" R{r_cur:g}"
    if l_cur is not None:
        skills += f" L{l_cur:g}"
    if s_cur is not None:
        skills += f" S{s_cur:g}"

    rec = _today_recommendation(cfg, snap, due)

    return (
        f"📚 IELTS · {countdown} · {target} · {skills} · "
        f"今日: {rec} · 待复习 {due}"
    )


def main() -> None:
    print(render())


if __name__ == "__main__":
    main()
