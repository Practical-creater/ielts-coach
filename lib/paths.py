"""Centralized filesystem layout for IELTS v3 data.

All ~/.ielts/ paths live here. Skills, CLIs, and dashboard all import from this
single source of truth so a rename only happens in one place.
"""

from __future__ import annotations

import os
from pathlib import Path

# Override for tests: set IELTS_HOME to redirect everything.
IELTS_HOME = Path(os.environ.get("IELTS_HOME", str(Path.home() / ".ielts")))

CONFIG_FILE = IELTS_HOME / "config.json"

WRITING_DIR = IELTS_HOME / "writing"
READING_DIR = IELTS_HOME / "reading"
SPEAKING_DIR = IELTS_HOME / "speaking"
LISTENING_DIR = IELTS_HOME / "listening"

SYNONYMS_DIR = IELTS_HOME / "synonyms"
SYNONYMS_FILE = SYNONYMS_DIR / "library.jsonl"

ERRORS_DIR = IELTS_HOME / "errors"
ERRORS_FILE = ERRORS_DIR / "tagged.jsonl"

VOCAB_DIR = IELTS_HOME / "vocab"
VOCAB_CARDS = VOCAB_DIR / "cards.jsonl"
VOCAB_REVIEWS = VOCAB_DIR / "reviews.jsonl"

SPEAKING_EXPRESSIONS = SPEAKING_DIR / "expressions.jsonl"

PLANS_DIR = IELTS_HOME / "plans"
CURRENT_PLAN = PLANS_DIR / "current.md"
PLANS_ARCHIVE = PLANS_DIR / "archive"

SNAPSHOTS_DIR = IELTS_HOME / "snapshots" / "daily"

BACKUPS_DIR = IELTS_HOME / "backups"

BIN_DIR = IELTS_HOME / "bin"

DASHBOARD_DIR = IELTS_HOME / "dashboard"

ALL_DATA_DIRS = (
    WRITING_DIR,
    READING_DIR,
    SPEAKING_DIR,
    LISTENING_DIR,
    SYNONYMS_DIR,
    ERRORS_DIR,
    VOCAB_DIR,
    PLANS_DIR,
    PLANS_ARCHIVE,
    SNAPSHOTS_DIR,
    BACKUPS_DIR,
    BIN_DIR,
)


def ensure_dirs() -> None:
    """Create every IELTS data dir if missing. Idempotent."""
    IELTS_HOME.mkdir(parents=True, exist_ok=True)
    for d in ALL_DATA_DIRS:
        d.mkdir(parents=True, exist_ok=True)


def repo_root() -> Path:
    """Resolve the source repo root from this file's location.

    lib/paths.py → <repo>/lib/paths.py → <repo>
    """
    return Path(__file__).resolve().parent.parent
