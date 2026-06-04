"""SQLite persistence for line count runs."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

from .counter import FileCounts, totals

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    extensions TEXT NOT NULL,
    created_at TEXT NOT NULL,
    code INTEGER NOT NULL,
    comment INTEGER NOT NULL,
    blank INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS files (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    code INTEGER NOT NULL,
    comment INTEGER NOT NULL,
    blank INTEGER NOT NULL
);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def save_run(conn: sqlite3.Connection, root: str, extensions: Sequence[str], counts: Iterable[FileCounts]) -> int:
    items = list(counts)
    summary = totals(items)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with conn:
        cursor = conn.execute(
            "INSERT INTO runs (root, extensions, created_at, code, comment, blank) VALUES (?, ?, ?, ?, ?, ?)",
            (root, ",".join(extensions), created, summary["code"], summary["comment"], summary["blank"]),
        )
        run_id = int(cursor.lastrowid)
        conn.executemany(
            "INSERT INTO files (run_id, path, code, comment, blank) VALUES (?, ?, ?, ?, ?)",
            [(run_id, item.path, item.code, item.comment, item.blank) for item in items],
        )
    return run_id


def load_run(conn: sqlite3.Connection, run_id: int) -> dict[str, object] | None:
    row = conn.execute(
        "SELECT id, root, extensions, created_at, code, comment, blank FROM runs WHERE id = ?",
        (run_id,),
    ).fetchone()
    if row is None:
        return None
    files = conn.execute(
        "SELECT path, code, comment, blank FROM files WHERE run_id = ? ORDER BY path",
        (run_id,),
    ).fetchall()
    return {
        "id": row[0],
        "root": row[1],
        "extensions": row[2].split(",") if row[2] else [],
        "created_at": row[3],
        "code": row[4],
        "comment": row[5],
        "blank": row[6],
        "files": [
            {"path": item[0], "code": item[1], "comment": item[2], "blank": item[3]}
            for item in files
        ],
    }


def list_runs(conn: sqlite3.Connection, limit: int = 10) -> list[dict[str, object]]:
    rows = conn.execute(
        "SELECT id, root, extensions, created_at, code, comment, blank FROM runs ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [
        {
            "id": row[0],
            "root": row[1],
            "extensions": row[2].split(",") if row[2] else [],
            "created_at": row[3],
            "code": row[4],
            "comment": row[5],
            "blank": row[6],
        }
        for row in rows
    ]
