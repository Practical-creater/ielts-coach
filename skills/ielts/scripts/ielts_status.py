#!/usr/bin/env python3
"""Print the /ielts-status one-liner. Thin wrapper around lib.status.main."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.status import main  # noqa: E402

if __name__ == "__main__":
    main()
