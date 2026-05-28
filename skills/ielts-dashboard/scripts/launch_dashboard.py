#!/usr/bin/env python3
"""Start/stop/status the Vite dev server for the IELTS dashboard."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))

from lib.paths import DASHBOARD_DIR  # noqa: E402

PID_FILE = DASHBOARD_DIR / ".dashboard.pid"
LOG_FILE = DASHBOARD_DIR / ".dashboard.log"
URL = "http://localhost:5173"


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def read_pid() -> int | None:
    if not PID_FILE.exists():
        return None
    try:
        return int(PID_FILE.read_text().strip())
    except ValueError:
        return None


def start() -> int:
    if not DASHBOARD_DIR.exists():
        print(f"ERROR: dashboard not installed at {DASHBOARD_DIR}", file=sys.stderr)
        print("Run install.sh from the source repo first.", file=sys.stderr)
        return 1

    existing = read_pid()
    if existing and is_running(existing):
        print(f"✅ Already running at {URL} (pid {existing})")
        return 0

    node_modules = DASHBOARD_DIR / "node_modules"
    if not node_modules.exists():
        print(f"→ Installing deps (first run, ~30s)...")
        rc = subprocess.call(
            ["npm", "install", "--prefer-offline", "--no-audit", "--loglevel=error"],
            cwd=DASHBOARD_DIR,
        )
        if rc != 0:
            print("ERROR: npm install failed", file=sys.stderr)
            return rc

    log = LOG_FILE.open("ab")
    proc = subprocess.Popen(
        ["npm", "run", "dev", "--", "--host", "127.0.0.1"],
        cwd=DASHBOARD_DIR,
        stdout=log, stderr=log,
        start_new_session=True,
    )
    PID_FILE.write_text(str(proc.pid))
    # Give Vite a moment to boot
    time.sleep(2)
    if not is_running(proc.pid):
        print("ERROR: process exited immediately — see " + str(LOG_FILE), file=sys.stderr)
        return 1
    print(f"✅ Dashboard running at {URL}")
    print(f"   PID {proc.pid} (logs: {LOG_FILE})")
    print(f"   Stop with: /ielts-dashboard stop")
    return 0


def stop() -> int:
    pid = read_pid()
    if pid is None:
        print("Not running (no pid file).")
        return 0
    if not is_running(pid):
        print(f"Stale pid file removed (pid {pid} not alive).")
        PID_FILE.unlink(missing_ok=True)
        return 0
    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    PID_FILE.unlink(missing_ok=True)
    print(f"Stopped pid {pid}.")
    return 0


def status() -> int:
    pid = read_pid()
    if pid is None:
        print("stopped")
        return 0
    if is_running(pid):
        print(f"running (pid {pid}) — {URL}")
        return 0
    print("stopped (stale pid file)")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Launch the IELTS dashboard")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--stop", action="store_true")
    g.add_argument("--status", action="store_true")
    args = p.parse_args()
    if args.stop:
        return stop()
    if args.status:
        return status()
    return start()


if __name__ == "__main__":
    sys.exit(main())
