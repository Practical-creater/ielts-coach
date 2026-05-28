"""Error-tag taxonomy + append helpers for ~/.ielts/errors/tagged.jsonl.

The controlled vocabulary lives at references/common_errors_tags.json (versioned).
This module loads it once, exposes a validator, and writes ErrorEvent rows.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date as Date
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from .paths import ERRORS_FILE, ensure_dirs, repo_root
from .schemas import ErrorEvent, Subject


@lru_cache(maxsize=1)
def load_taxonomy() -> dict:
    """Read references/common_errors_tags.json once per process."""
    path = repo_root() / "references" / "common_errors_tags.json"
    if not path.exists():
        # When installed to ~/.claude/skills/, the references live alongside
        # this lib in a copy of the repo. Fall back to a packaged copy.
        path = Path(__file__).parent.parent / "references" / "common_errors_tags.json"
    return json.loads(path.read_text(encoding="utf-8"))


def valid_tags(subject: Subject | None = None) -> set[str]:
    """All tags for one subject, or every tag across subjects."""
    tax = load_taxonomy()
    if subject is not None:
        return set(tax["subjects"].get(subject, {}).keys())
    return {
        tag
        for subj in tax["subjects"].values()
        for tag in subj.keys()
    }


def is_valid_tag(tag: str, subject: Subject | None = None) -> bool:
    return tag in valid_tags(subject)


def append_events(events: Iterable[ErrorEvent]) -> int:
    """Append one or more ErrorEvent rows to errors/tagged.jsonl.

    Returns the count appended. Unknown tags raise ValueError before any write,
    so a malformed batch never partially commits.
    """
    ensure_dirs()
    rows = list(events)
    for ev in rows:
        if not is_valid_tag(ev.tag, ev.subject):
            raise ValueError(
                f"Unknown error tag '{ev.tag}' for subject '{ev.subject}'. "
                f"Add it to references/common_errors_tags.json first."
            )
    with ERRORS_FILE.open("a", encoding="utf-8") as f:
        for ev in rows:
            f.write(ev.model_dump_json() + "\n")
    return len(rows)


def parse_tag_list(spec: str) -> list[str]:
    """Parse a comma-separated tag string from a CLI argument.

    'tr:underdeveloped, lr:collocation , gra:tense' →
        ['tr:underdeveloped', 'lr:collocation', 'gra:tense']
    """
    return [t.strip() for t in spec.split(",") if t.strip()]


def read_all_events() -> list[ErrorEvent]:
    """Stream every event row, skipping malformed lines (warnings to stderr)."""
    import sys

    if not ERRORS_FILE.exists():
        return []
    out: list[ErrorEvent] = []
    for i, line in enumerate(ERRORS_FILE.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(ErrorEvent.model_validate_json(line))
        except Exception as e:  # noqa: BLE001
            print(f"[errors.py] skip line {i}: {e}", file=sys.stderr)
    return out


def top_tags(events: list[ErrorEvent] | None = None, n: int = 10) -> list[tuple[str, int]]:
    """Top-N most frequent error tags, descending. Uses all events if None."""
    if events is None:
        events = read_all_events()
    counter = Counter(ev.tag for ev in events)
    return counter.most_common(n)


def tag_counts_since(
    cutoff: Date, events: list[ErrorEvent] | None = None
) -> dict[str, int]:
    """Tag → count for events on/after cutoff."""
    if events is None:
        events = read_all_events()
    return dict(Counter(ev.tag for ev in events if ev.date >= cutoff))
