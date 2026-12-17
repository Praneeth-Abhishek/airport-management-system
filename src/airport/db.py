"""Database connection and setup."""

import os
import sqlite3
from pathlib import Path

SQL_DIR = Path(__file__).parent / "sql"
DEFAULT_DB_PATH = os.environ.get("AIRPORT_DB", "airport.db")


def connect(path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a connection with dict-like rows and foreign keys turned on."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection, seed: bool = True) -> None:
    """Create all tables, views and triggers, and optionally load sample data."""
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    if seed:
        conn.executescript((SQL_DIR / "seed.sql").read_text(encoding="utf-8"))
    conn.commit()


def is_initialized(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'flights'"
    ).fetchone()
    return row is not None


def open_database(path: str | Path = DEFAULT_DB_PATH, reset: bool = False) -> sqlite3.Connection:
    """Connect, creating the schema and sample data on first use (or when reset)."""
    conn = connect(path)
    if reset or not is_initialized(conn):
        init_db(conn)
    return conn
