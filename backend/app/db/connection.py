"""SQLite connection management."""

import os
import sqlite3
from pathlib import Path


def get_db(db_path: str | None = None) -> sqlite3.Connection:
    """Return a configured SQLite connection.

    Args:
        db_path: Explicit path to the database file. If None, uses DB_PATH
                 env var, falling back to db/finally.db relative to project root.
    """
    if db_path is None:
        db_path = os.environ.get("DB_PATH")
    if db_path is None:
        project_root = Path(__file__).resolve().parents[3]
        db_path = str(project_root / "db" / "finally.db")

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn
