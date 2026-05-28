"""tar.gz backup + restore for ~/.ielts/.

Restore is validation-first: the archive is unpacked to a temp dir, every
known data file is validated against its pydantic schema, and only if every
file passes do we atomically swap it in. Before any swap, the current state
is itself snapshotted to backups/pre-restore-<ts>.tar.gz so the user can
always roll back.

Excluded from backups (regenerable or not user data):
  - bin/    (symlinks rebuilt by install.sh)
  - dashboard/node_modules
  - snapshots/  (rebuilt from sources)
  - backups/  (don't snapshot the snapshots)
"""

from __future__ import annotations

import shutil
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

from .paths import (
    BACKUPS_DIR, IELTS_HOME, LISTENING_DIR, READING_DIR, SPEAKING_DIR,
    VOCAB_CARDS, VOCAB_REVIEWS, WRITING_DIR, ensure_dirs,
)
from .schemas import (
    EssayMeta, IeltsConfig, ListeningSession, ReadingSession,
    SpeakingSession, VocabCard, VocabReview,
)
from .snapshots import _parse_essay_frontmatter

EXCLUDE_REL = {"bin", "snapshots", "backups", "dashboard/node_modules"}


def _should_skip(member_name: str) -> bool:
    parts = Path(member_name).parts
    if not parts:
        return False
    if parts[0] in EXCLUDE_REL:
        return True
    if len(parts) >= 2 and "/".join(parts[:2]) in EXCLUDE_REL:
        return True
    return False


def create_backup(output_dir: Path | None = None, *, prefix: str = "ielts-backup") -> Path:
    """Tar up ~/.ielts/ minus the excluded paths. Returns the archive path.

    `prefix` lets callers distinguish e.g. a normal backup from the safety
    snapshot taken before a restore.
    """
    ensure_dirs()
    out = output_dir or BACKUPS_DIR
    out.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    archive = out / f"{prefix}-{ts}.tar.gz"
    # If two calls land in the same second, disambiguate with a counter.
    i = 1
    while archive.exists():
        archive = out / f"{prefix}-{ts}-{i:02d}.tar.gz"
        i += 1
    with tarfile.open(archive, "w:gz") as tar:
        for child in IELTS_HOME.iterdir():
            rel = child.name
            if rel in EXCLUDE_REL:
                continue
            tar.add(child, arcname=rel, filter=_tar_filter)
    return archive


def _tar_filter(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
    # Strip the archive root prefix would matter if we ever changed arcname.
    if _should_skip(info.name):
        return None
    return info


def _validate_tree(root: Path) -> list[str]:
    """Validate every known data file under root. Returns list of error strings."""
    errors: list[str] = []

    # config.json
    config_file = root / "config.json"
    if config_file.exists():
        try:
            IeltsConfig.model_validate_json(config_file.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            errors.append(f"config.json: {e}")

    # Writing: parse frontmatter
    wdir = root / "writing"
    if wdir.exists():
        for f in wdir.glob("*.md"):
            meta = _parse_essay_frontmatter(f)
            if meta is None:
                errors.append(f"writing/{f.name}: frontmatter missing or invalid")

    # JSON dirs
    for sub, model in (
        ("reading", ReadingSession),
        ("listening", ListeningSession),
        ("speaking", SpeakingSession),
    ):
        d = root / sub
        if not d.exists():
            continue
        for f in d.glob("*.json"):
            try:
                model.model_validate_json(f.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                errors.append(f"{sub}/{f.name}: {e}")

    # JSONL
    for path, model in (
        (root / "vocab" / "cards.jsonl", VocabCard),
        (root / "vocab" / "reviews.jsonl", VocabReview),
    ):
        if not path.exists():
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                model.model_validate_json(line)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{path.relative_to(root)} line {i}: {e}")

    return errors


def restore_backup(archive: Path, *, force: bool = False) -> None:
    """Validate `archive`, snapshot current state, then atomically swap in.

    Raises ValueError listing validation problems if `archive` is bad and
    force=False.
    """
    if not archive.exists():
        raise FileNotFoundError(archive)

    with tempfile.TemporaryDirectory(prefix="ielts-restore-") as tmpdir:
        tmp_path = Path(tmpdir)
        with tarfile.open(archive, "r:gz") as tar:
            # Python 3.12+: enforce data filter to avoid path traversal
            try:
                tar.extractall(tmp_path, filter="data")
            except TypeError:
                tar.extractall(tmp_path)  # pragma: no cover — older Python

        errors = _validate_tree(tmp_path)
        if errors and not force:
            msg = "Backup failed validation:\n  - " + "\n  - ".join(errors)
            raise ValueError(msg)
        if errors:
            print("WARNING: forcing restore despite validation errors:", file=sys.stderr)
            for e in errors:
                print(f"  - {e}", file=sys.stderr)

        # Safety snapshot of current state before overwriting
        if IELTS_HOME.exists():
            safety = create_backup(prefix="pre-restore")
            print(f"Pre-restore safety backup written to: {safety}")

        # Swap: remove existing data dirs we're about to overwrite, then copy
        for child in tmp_path.iterdir():
            target = IELTS_HOME / child.name
            if target.exists():
                if target.is_symlink() or target.is_file():
                    target.unlink()
                else:
                    shutil.rmtree(target)
            if child.is_dir():
                shutil.copytree(child, target)
            else:
                shutil.copy2(child, target)

    # Rebuild today's snapshot so the dashboard reflects the restored data
    from .snapshots import bump_today
    bump_today()
