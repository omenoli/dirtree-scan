"""SQLite index for directory scan results."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS entries (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    depth INTEGER NOT NULL,
    size INTEGER NOT NULL,
    is_dir INTEGER NOT NULL
);
'''


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


def save_scan(db_path: Path, root: Path, entries: Iterable[object]) -> int:
    connection = connect(db_path)
    rows = [
        (entry.path, entry.depth, entry.size, int(entry.is_dir))
        for entry in entries
    ]
    with connection:
        cursor = connection.execute('INSERT INTO scans(root) VALUES (?)', (str(root),))
        scan_id = int(cursor.lastrowid)
        connection.executemany(
            'INSERT INTO entries(scan_id, path, depth, size, is_dir) VALUES (?, ?, ?, ?, ?)',
            [(scan_id, *row) for row in rows],
        )
    connection.close()
    return scan_id


def latest_scan(connection: sqlite3.Connection) -> int | None:
    row = connection.execute('SELECT id FROM scans ORDER BY id DESC LIMIT 1').fetchone()
    return None if row is None else int(row['id'])


def load_entries(connection: sqlite3.Connection, scan_id: int) -> list[sqlite3.Row]:
    return list(
        connection.execute(
            'SELECT path, depth, size, is_dir FROM entries WHERE scan_id = ? ORDER BY path',
            (scan_id,),
        )
    )


def summarize(connection: sqlite3.Connection, scan_id: int) -> dict[str, int]:
    row = connection.execute(
        '''
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN is_dir = 0 THEN 1 ELSE 0 END) AS files,
            SUM(CASE WHEN is_dir = 1 THEN 1 ELSE 0 END) AS directories,
            COALESCE(SUM(CASE WHEN is_dir = 0 THEN size ELSE 0 END), 0) AS bytes
        FROM entries
        WHERE scan_id = ?
        ''',
        (scan_id,),
    ).fetchone()
    return {
        'total': int(row['total']),
        'files': int(row['files'] or 0),
        'directories': int(row['directories'] or 0),
        'bytes': int(row['bytes'] or 0),
    }
