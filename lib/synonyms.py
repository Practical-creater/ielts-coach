"""Append + dedupe helpers for ~/.ielts/synonyms/library.jsonl.

The library is append-only on disk (preserves history) but logically
deduplicated by (source, target) — when the same pair comes in again, we
increment seen_count and append a new context instead of writing a duplicate
row. A periodic 'compact' rewrites the file with one row per pair.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date as Date
from typing import Iterable

from .paths import SYNONYMS_FILE, ensure_dirs
from .schemas import Subject, SynonymPair, SynonymRecord


def _normalize(s: str) -> str:
    return s.strip().lower()


def _key(source: str, target: str) -> tuple[str, str]:
    return (_normalize(source), _normalize(target))


def load_all() -> dict[tuple[str, str], SynonymRecord]:
    """Reduce the JSONL stream into the latest-state dict, keyed by (src, tgt).

    Multiple rows for the same pair are folded: seen_count summed, contexts
    concatenated and de-duplicated, first_seen kept as the earliest date.
    """
    if not SYNONYMS_FILE.exists():
        return {}
    state: dict[tuple[str, str], SynonymRecord] = {}
    for line in SYNONYMS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = SynonymRecord.model_validate_json(line)
        except Exception:
            # Skip malformed; the dashboard surface this via the warning lane.
            continue
        k = _key(rec.source, rec.target)
        prev = state.get(k)
        if prev is None:
            state[k] = rec
        else:
            prev.seen_count += rec.seen_count
            for ctx in rec.contexts:
                if ctx and ctx not in prev.contexts:
                    prev.contexts.append(ctx)
            if rec.first_seen < prev.first_seen:
                prev.first_seen = rec.first_seen
    return state


def append_pairs(
    pairs: Iterable[SynonymPair],
    subject: Subject,
    seen_date: Date,
) -> int:
    """Append new SynonymRecord rows for the given pairs.

    Pairs already in the on-disk library are still appended (as +1 increment
    rows) so the timeline of when each pair was reinforced is preserved. The
    loader folds them back into a single logical record.
    """
    ensure_dirs()
    rows: list[SynonymRecord] = []
    for p in pairs:
        if not p.source.strip() or not p.target.strip():
            continue
        rows.append(
            SynonymRecord(
                first_seen=seen_date,
                source=p.source.strip(),
                target=p.target.strip(),
                subject=subject,
                contexts=[p.context] if p.context else [],
                seen_count=1,
            )
        )
    with SYNONYMS_FILE.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(r.model_dump_json() + "\n")
    return len(rows)


def parse_pair_spec(spec: str) -> list[SynonymPair]:
    """Parse a CLI synonym string into SynonymPair list.

    Format: 'decline→deteriorate; increase→soar; significant->substantial'
    Both → and -> accepted as the arrow.
    """
    out: list[SynonymPair] = []
    for chunk in spec.replace("->", "→").split(";"):
        chunk = chunk.strip()
        if not chunk or "→" not in chunk:
            continue
        src, tgt = chunk.split("→", 1)
        src, tgt = src.strip(), tgt.strip()
        if src and tgt:
            out.append(SynonymPair(source=src, target=tgt))
    return out


def compact_library() -> int:
    """Rewrite library.jsonl with one row per (source, target). Returns row count."""
    state = load_all()
    ensure_dirs()
    tmp = SYNONYMS_FILE.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for rec in state.values():
            f.write(rec.model_dump_json() + "\n")
    tmp.replace(SYNONYMS_FILE)
    return len(state)


def search(query: str, limit: int = 50) -> list[SynonymRecord]:
    """Substring match against source or target. Case-insensitive."""
    q = query.strip().lower()
    if not q:
        return list(load_all().values())[:limit]
    return [
        r for r in load_all().values()
        if q in r.source.lower() or q in r.target.lower()
    ][:limit]


def group_by_source() -> dict[str, list[SynonymRecord]]:
    """source word → list of all its target synonyms."""
    out: dict[str, list[SynonymRecord]] = defaultdict(list)
    for rec in load_all().values():
        out[rec.source].append(rec)
    return dict(out)
