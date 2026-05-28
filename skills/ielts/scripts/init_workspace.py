#!/usr/bin/env python3
"""First-run setup for ~/.ielts/.

Two modes:
  --check         → prints `ready` (config exists & parses) or `needs-init`
  --init ...      → builds the directory tree and writes config.json
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import CONFIG_FILE, ensure_dirs  # noqa: E402
from lib.schemas import IeltsConfig  # noqa: E402


def check() -> int:
    if not CONFIG_FILE.exists():
        print("needs-init")
        return 0
    try:
        IeltsConfig.model_validate_json(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        print("needs-init")
        return 0
    print("ready")
    return 0


def init(args) -> int:
    ensure_dirs()
    cfg = IeltsConfig(
        target_band=args.target,
        exam_date=date.fromisoformat(args.exam_date) if args.exam_date != "none" else None,
        current_levels={
            "L": args.listening,
            "R": args.reading,
            "W": args.writing,
            "S": args.speaking,
        },
        locale="zh-CN",
    )
    CONFIG_FILE.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
    print("init complete")
    print(f"  config:   {CONFIG_FILE}")
    print(f"  target:   {cfg.target_band}")
    print(f"  exam:     {cfg.exam_date or 'not set'}")
    print(f"  levels:   L{cfg.current_levels['L']} R{cfg.current_levels['R']} "
          f"W{cfg.current_levels['W']} S{cfg.current_levels['S']}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Initialize ~/.ielts/")
    p.add_argument("--check", action="store_true")
    p.add_argument("--init", action="store_true")
    p.add_argument("--target", type=float, default=7.0)
    p.add_argument("--exam-date", default="none",
                   help="YYYY-MM-DD or 'none'")
    p.add_argument("--listening", type=float, default=6.0)
    p.add_argument("--reading", type=float, default=6.0)
    p.add_argument("--writing", type=float, default=6.0)
    p.add_argument("--speaking", type=float, default=6.0)
    args = p.parse_args()

    if args.check:
        return check()
    if args.init:
        return init(args)
    p.error("must pass --check or --init")


if __name__ == "__main__":
    sys.exit(main())
