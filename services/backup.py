"""Safe SQLite backup and restore helpers."""

from datetime import datetime
from pathlib import Path
import sqlite3

from database import DB_PATH, get_connection


def create_backup(destination=None):
    if destination is None:
        folder = DB_PATH.parent / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / f"proyojon-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    destination = Path(destination).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as source:
        target = sqlite3.connect(destination)
        try:
            source.backup(target)
        finally:
            target.close()
    if not validate_backup(destination):
        destination.unlink(missing_ok=True)
        raise ValueError("Backup validation failed")
    return destination


def create_daily_backup():
    """Create one automatic snapshot per local day, reusing a valid existing one."""
    folder = DB_PATH.parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    prefix = f"proyojon-{datetime.now():%Y%m%d}-"
    for candidate in sorted(folder.glob(f"{prefix}*.db"), reverse=True):
        if validate_backup(candidate):
            return candidate
    return create_backup()


def validate_backup(path, require_application=False):
    try:
        with sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True) as connection:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok" or connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
                return False
            if require_application:
                tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"users", "medicines"}.issubset(tables):
                    return False
            return True
    except (sqlite3.Error, OSError):
        return False


def restore_backup(source_path, confirmed=False):
    """Restore only after explicit caller confirmation, preserving current DB first."""
    source_path = Path(source_path).expanduser().resolve()
    if not confirmed:
        raise PermissionError("Restore requires explicit confirmation")
    if source_path == DB_PATH.resolve():
        raise ValueError("Choose a separate backup file")
    if not validate_backup(source_path, require_application=True):
        raise ValueError("Selected file is not a valid PROYOJON database backup")
    create_backup()
    replacement = DB_PATH.with_suffix(DB_PATH.suffix + ".restore.tmp")
    with sqlite3.connect(f"file:{source_path}?mode=ro", uri=True) as source:
        target = sqlite3.connect(replacement)
        try:
            source.backup(target)
        finally:
            target.close()
    if not validate_backup(replacement):
        replacement.unlink(missing_ok=True)
        raise ValueError("Restored database validation failed")
    replacement.replace(DB_PATH)
