#!/usr/bin/env python3
"""Archive a new plan markdown to ~/.ielts/plans/current.md.

The old current.md (if any) is moved to plans/archive/<timestamp>.md so the
history is never lost. Input is the full plan markdown via stdin or a file.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import CURRENT_PLAN, PLANS_ARCHIVE, ensure_dirs  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Write a new IELTS study plan")
    p.add_argument("--input-file", required=True,
                   help="Path to plan markdown, or '-' for stdin")
    args = p.parse_args()

    if args.input_file == "-":
        content = sys.stdin.read()
    else:
        content = Path(args.input_file).read_text(encoding="utf-8")

    if not content.strip():
        print("ERROR: empty plan content", file=sys.stderr)
        return 1

    ensure_dirs()

    # Archive the previous plan
    if CURRENT_PLAN.exists():
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = PLANS_ARCHIVE / f"{ts}.md"
        shutil.move(str(CURRENT_PLAN), str(dest))
        print(f"archived: {dest}")

    CURRENT_PLAN.write_text(content, encoding="utf-8")
    print(f"current:  {CURRENT_PLAN}")
    print(f"size:     {len(content)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
