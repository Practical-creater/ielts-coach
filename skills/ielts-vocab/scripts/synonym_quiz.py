#!/usr/bin/env python3
"""Sample synonym pairs from the library for a quiz."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.synonyms import group_by_source  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Sample synonym pairs for a quiz")
    p.add_argument("--limit", type=int, default=15)
    p.add_argument("--min-targets", type=int, default=1,
                   help="Only include source words with at least N targets")
    args = p.parse_args()

    groups = group_by_source()
    eligible = [
        (src, [r.target for r in recs])
        for src, recs in groups.items()
        if len(recs) >= args.min_targets
    ]
    random.shuffle(eligible)
    selected = eligible[: args.limit]

    print(json.dumps(
        [{"source": s, "targets": sorted(set(t))} for s, t in selected],
        ensure_ascii=False, indent=2,
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
