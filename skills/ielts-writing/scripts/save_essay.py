#!/usr/bin/env python3
"""Archive one essay-grading session into ~/.ielts/.

Called as the last step of /ielts-writing. Writes:
  - ~/.ielts/writing/YYYY-MM-DD_essay-NNN.md  (frontmatter + essay + AI report)
  - +N rows to ~/.ielts/errors/tagged.jsonl
  - +N rows to ~/.ielts/synonyms/library.jsonl
  - rebuilt ~/.ielts/snapshots/daily/YYYY-MM-DD.json

Refuses to write anything if the band scores, tags, or synonyms fail
validation — partial writes would corrupt the dashboard.

Outputs the new essay_id on success so the skill can echo it to the user.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

# Make lib/ importable: the install.sh copies lib/ next to the skill.
HERE = Path(__file__).resolve().parent.parent  # skills/ielts-writing/
sys.path.insert(0, str(HERE))
# Also try the dev-repo layout (lib/ is two levels up)
sys.path.insert(0, str(HERE.parent.parent))

from lib.errors import append_events, parse_tag_list  # noqa: E402
from lib.paths import WRITING_DIR, ensure_dirs  # noqa: E402
from lib.schemas import EssayMeta, ErrorEvent  # noqa: E402
from lib.snapshots import bump_today  # noqa: E402
from lib.synonyms import append_pairs, parse_pair_spec  # noqa: E402


def next_essay_id(today: date) -> tuple[str, Path]:
    """Find the next free essay-YYYYMMDD-NNN id for `today`."""
    ensure_dirs()
    stem = today.isoformat()
    existing = sorted(WRITING_DIR.glob(f"{stem}_essay-*.md"))
    n = 1
    if existing:
        # Filenames look like 2026-05-28_essay-003.md → take the trailing NNN
        last = existing[-1].stem  # 2026-05-28_essay-003
        try:
            n = int(last.rsplit("-", 1)[-1]) + 1
        except ValueError:
            n = len(existing) + 1
    essay_id = f"essay-{today.strftime('%Y%m%d')}-{n:03d}"
    path = WRITING_DIR / f"{stem}_essay-{n:03d}.md"
    return essay_id, path


def read_text_arg(value: str) -> str:
    """Accept either a literal string, '-' for stdin, or a file path.

    Long literals would blow past the OS filename limit if we naively called
    Path.exists(), so only attempt path resolution when the value is short
    enough to plausibly be a path.
    """
    if value == "-":
        return sys.stdin.read()
    if len(value) <= 255 and "\n" not in value:
        try:
            p = Path(value)
            if p.exists() and p.is_file():
                return p.read_text(encoding="utf-8")
        except OSError:
            pass
    return value


def render_frontmatter(meta: EssayMeta) -> str:
    """Hand-render a flat YAML frontmatter that lib/snapshots can parse back."""
    def fmt_list(items: list[str]) -> str:
        if not items:
            return "[]"
        # Always quote items to be safe with colons/arrows
        inner = ", ".join(f'"{x}"' for x in items)
        return f"[{inner}]"

    lines = [
        "---",
        f"schema_version: {meta.schema_version}",
        f"essay_id: {meta.essay_id}",
        f"date: {meta.date.isoformat()}",
        f'task_type: "{meta.task_type}"',
        f'module: "{meta.module}"',
        f'prompt_title: "{meta.prompt_title.replace(chr(34), chr(39))}"',
        f"word_count: {meta.word_count}",
        f"band_overall: {meta.band_overall}",
        f"band_tr: {meta.band_tr}",
        f"band_cc: {meta.band_cc}",
        f"band_lr: {meta.band_lr}",
        f"band_gra: {meta.band_gra}",
        f"error_tags: {fmt_list(meta.error_tags)}",
        f"synonyms_used: {fmt_list(meta.synonyms_used)}",
        "---",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description="Archive an essay grading session")
    p.add_argument("--task", choices=["1", "2"], required=True)
    p.add_argument("--module", choices=["Academic", "General Training"], required=True)
    p.add_argument("--prompt-title", required=True)
    p.add_argument("--essay-file", required=True,
                   help="Path to essay file, '-' for stdin, or literal essay text")
    p.add_argument("--report-file", required=True,
                   help="Path to AI report file, '-' for stdin, or literal report text")
    p.add_argument("--tr", type=float, required=True)
    p.add_argument("--cc", type=float, required=True)
    p.add_argument("--lr", type=float, required=True)
    p.add_argument("--gra", type=float, required=True)
    p.add_argument("--overall", type=float, required=True)
    p.add_argument("--error-tags", default="",
                   help="Comma-separated tags, must match references/common_errors_tags.json")
    p.add_argument("--synonyms", default="",
                   help="Pairs like 'decline→deteriorate;significant→substantial'")
    p.add_argument("--date", default=None,
                   help="ISO date (YYYY-MM-DD); defaults to today")
    args = p.parse_args()

    essay_text = read_text_arg(args.essay_file)
    report_text = read_text_arg(args.report_file)
    word_count = len(essay_text.split())

    today = date.fromisoformat(args.date) if args.date else date.today()
    essay_id, out_path = next_essay_id(today)

    tags = parse_tag_list(args.error_tags)
    pairs = parse_pair_spec(args.synonyms)

    # Build + validate metadata BEFORE we touch the disk.
    meta = EssayMeta(
        essay_id=essay_id,
        date=today,
        task_type=f"Task {args.task}",  # type: ignore[arg-type]
        module=args.module,  # type: ignore[arg-type]
        prompt_title=args.prompt_title,
        word_count=word_count,
        band_overall=args.overall,
        band_tr=args.tr,
        band_cc=args.cc,
        band_lr=args.lr,
        band_gra=args.gra,
        error_tags=tags,
        synonyms_used=[f"{p.source}→{p.target}" for p in pairs],
    )

    # Build error events (validated by the tag check inside append_events).
    events = [
        ErrorEvent(
            date=today, subject="writing", tag=t,
            evidence="", source_id=essay_id,
        )
        for t in tags
    ]
    # Dry-run validation: append_events validates tags first; do it here too
    # so we fail fast before writing the markdown file.
    if events:
        # Reuse the validator without mutating disk by calling is_valid_tag.
        from lib.errors import is_valid_tag
        bad = [e.tag for e in events if not is_valid_tag(e.tag, "writing")]
        if bad:
            print(
                f"ERROR: unknown writing error tags: {bad}\n"
                f"See references/common_errors_tags.json for the allowed set.",
                file=sys.stderr,
            )
            return 2

    # Write the essay file
    ensure_dirs()
    body = (
        render_frontmatter(meta)
        + f"# Prompt\n{args.prompt_title}\n\n"
        + f"# User essay ({word_count} words)\n\n{essay_text.strip()}\n\n"
        + f"# AI feedback\n\n{report_text.strip()}\n"
    )
    out_path.write_text(body, encoding="utf-8")

    # Append event streams
    n_err = append_events(events) if events else 0
    n_syn = append_pairs(pairs, subject="writing", seen_date=today) if pairs else 0

    # Refresh today's snapshot
    snap_path = bump_today(today)

    print(f"essay_id: {essay_id}")
    print(f"saved:    {out_path}")
    print(f"errors:   +{n_err}")
    print(f"synonyms: +{n_syn}")
    print(f"snapshot: {snap_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
