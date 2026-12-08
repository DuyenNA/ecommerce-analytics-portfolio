"""Small helper so every notebook talks to the warehouse the same way."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "ecommerce.db"
SQL_DIR = ROOT / "sql"

_conn: sqlite3.Connection | None = None


def connect() -> sqlite3.Connection:
    """Open (once) a read-only-ish connection to the local warehouse."""
    global _conn
    if _conn is None:
        if not DB_PATH.exists():
            raise FileNotFoundError(
                f"{DB_PATH} not found - run `python src/build_warehouse.py` first.")
        _conn = sqlite3.connect(DB_PATH)
    return _conn


def q(sql: str) -> pd.DataFrame:
    """Run an inline query."""
    return pd.read_sql_query(sql, connect())


def sql_text(name: str) -> str:
    """Read a saved query from sql/ (name with or without the .sql suffix)."""
    path = SQL_DIR / (name if name.endswith(".sql") else f"{name}.sql")
    return path.read_text()


def run_sql_file(name: str) -> pd.DataFrame:
    """Run one of the saved queries in sql/ and return the result."""
    return pd.read_sql_query(sql_text(name), connect())
