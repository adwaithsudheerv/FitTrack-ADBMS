"""
FitTrack Database Access Layer.
Provides safe context-managed SQLite connections with Foreign Key enforcement
and clean row-to-dictionary mapping.
"""

from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Iterator

from db_init import DB_PATH, ensure_database_ready


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys and Row factory enabled."""
    target = Path(db_path) if db_path else DB_PATH
    conn = sqlite3.connect(str(target), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection and closing it deterministically."""
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    """Convert sqlite3.Row sequence into plain Python dictionaries."""
    return [dict(r) for r in rows]


def bootstrap_database() -> Path:
    """Ensure the database exists and all required tables are seeded."""
    return ensure_database_ready(DB_PATH)
