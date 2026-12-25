"""Safe SQLite backup and restore helpers."""

from datetime import datetime
from pathlib import Path
import sqlite3

from database import DB_PATH, get_connection


def create_backup(destination=None):
    if destination is None:
        folder = DB_PATH.parent.parent / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / f"proyojon-{datetime.now():%Y%m%d-%H%M%S}.db"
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


def validate_backup(path):
    try:
        with sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True) as connection:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
            return result == "ok"
    except (sqlite3.Error, OSError):
        return False


def restore_backup(source_path, confirmed=False):
    """Restore only after explicit caller confirmation, preserving current DB first."""
    source_path = Path(source_path).expanduser().resolve()
    if not confirmed:
        raise PermissionError("Restore requires explicit confirmation")
    if source_path == DB_PATH.resolve():
        raise ValueError("Choose a separate backup file")
    if not validate_backup(source_path):
        raise ValueError("Selected file is not a valid SQLite backup")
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
