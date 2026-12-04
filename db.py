"""SQLite data layer for DispatchBoard (standard library only)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS shipments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    origin      TEXT NOT NULL,
    destination TEXT NOT NULL,
    priority    TEXT NOT NULL DEFAULT 'ROUTINE',
    status      TEXT NOT NULL DEFAULT 'SCHEDULED',
    driver      TEXT,
    pickup_by   TEXT NOT NULL,
    notes       TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(path: str | Path = "dispatchboard.db") -> sqlite3.Connection:
    # check_same_thread=False: ThreadingHTTPServer handles each request on
    # its own thread, and sqlite3 connections are thread-bound by default.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def create_shipment(conn: sqlite3.Connection, data: dict) -> dict:
    cur = conn.execute(
        """INSERT INTO shipments (origin, destination, priority, driver, pickup_by, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            data["origin"],
            data["destination"],
            data.get("priority", "ROUTINE"),
            data.get("driver"),
            data["pickup_by"],
            data.get("notes", ""),
        ),
    )
    conn.commit()
    return get_shipment(conn, cur.lastrowid)


def get_shipment(conn: sqlite3.Connection, shipment_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM shipments WHERE id = ?", (shipment_id,)).fetchone()
    return dict(row) if row else None


def list_shipments(conn: sqlite3.Connection, status: str | None = None) -> list[dict]:
    if status:
        rows = conn.execute(
            "SELECT * FROM shipments WHERE status = ?", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM shipments").fetchall()
    return [dict(r) for r in rows]


def update_status(conn: sqlite3.Connection, shipment_id: int, status: str) -> dict:
    conn.execute("UPDATE shipments SET status = ? WHERE id = ?", (status, shipment_id))
    conn.commit()
    return get_shipment(conn, shipment_id)


def assign_driver(conn: sqlite3.Connection, shipment_id: int, driver: str) -> dict:
    conn.execute("UPDATE shipments SET driver = ? WHERE id = ?", (driver, shipment_id))
    conn.commit()
    return get_shipment(conn, shipment_id)
