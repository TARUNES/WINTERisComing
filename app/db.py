"""SQLite storage for ShopFloor Voice.

We use the stdlib sqlite3 module (no ORM) to keep the prototype tiny and
dependency-light. The DB is seeded from the JSON fixtures in data/ on first
start. Pass an explicit db_path in tests to get an isolated database.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_DB = ROOT / "shopfloor.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS machines (
    id TEXT PRIMARY KEY, type TEXT, name TEXT, line TEXT,
    status TEXT, down_since TEXT
);
CREATE TABLE IF NOT EXISTS parts (
    sku TEXT PRIMARY KEY, name TEXT, stock INTEGER, reserved INTEGER, location TEXT
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, machine_id TEXT,
    machine_type TEXT, symptom TEXT, root_cause TEXT, fix TEXT,
    parts_used TEXT, manual_page INTEGER, technician TEXT
);
CREATE TABLE IF NOT EXISTS manual_excerpts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, doc TEXT, page INTEGER,
    machine_type TEXT, text TEXT
);
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, machine_id TEXT,
    machine_type TEXT, author TEXT, text TEXT
);
CREATE TABLE IF NOT EXISTS technicians (
    id TEXT PRIMARY KEY, name TEXT, skills TEXT, whatsapp TEXT
);
CREATE TABLE IF NOT EXISTS work_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, machine_id TEXT,
    symptom TEXT, priority TEXT, technician TEXT, part_sku TEXT,
    manual_page INTEGER, status TEXT
);
CREATE TABLE IF NOT EXISTS whatsapp_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, "to" TEXT,
    recipient_name TEXT, body TEXT, mode TEXT
);
CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, machine_id TEXT,
    machine_type TEXT, symptom TEXT, what_worked TEXT, parts_used TEXT,
    author TEXT, approved INTEGER DEFAULT 0
);
"""


def connect(db_path: str | os.PathLike | None = None) -> sqlite3.Connection:
    path = str(db_path or os.environ.get("SHOPFLOOR_DB") or DEFAULT_DB)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _load(name: str) -> list[dict[str, Any]]:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def init_db(conn: sqlite3.Connection, *, force: bool = False) -> None:
    """Create schema and seed fixtures if the DB is empty."""
    conn.executescript(SCHEMA)
    conn.commit()
    already = conn.execute("SELECT COUNT(*) AS c FROM machines").fetchone()["c"]
    if already and not force:
        return
    if force:
        for t in ("machines", "parts", "tickets", "manual_excerpts", "chats",
                  "technicians", "work_orders", "whatsapp_log", "knowledge"):
            conn.execute(f"DELETE FROM {t}")

    for m in _load("machines.json"):
        conn.execute(
            "INSERT OR REPLACE INTO machines VALUES (?,?,?,?,?,?)",
            (m["id"], m["type"], m["name"], m["line"], m["status"], m["down_since"]),
        )
    for p in _load("parts.json"):
        conn.execute(
            "INSERT OR REPLACE INTO parts VALUES (?,?,?,?,?)",
            (p["sku"], p["name"], p["stock"], p["reserved"], p["location"]),
        )
    for t in _load("tickets.json"):
        conn.execute(
            "INSERT INTO tickets (date,machine_id,machine_type,symptom,root_cause,"
            "fix,parts_used,manual_page,technician) VALUES (?,?,?,?,?,?,?,?,?)",
            (t["date"], t["machine_id"], t["machine_type"], t["symptom"],
             t["root_cause"], t["fix"], t["parts_used"], t["manual_page"], t["technician"]),
        )
    for e in _load("manuals.json"):
        conn.execute(
            "INSERT INTO manual_excerpts (doc,page,machine_type,text) VALUES (?,?,?,?)",
            (e["doc"], e["page"], e["machine_type"], e["text"]),
        )
    for c in _load("chats.json"):
        conn.execute(
            "INSERT INTO chats (date,machine_id,machine_type,author,text) VALUES (?,?,?,?,?)",
            (c["date"], c["machine_id"], c["machine_type"], c["author"], c["text"]),
        )
    for t in _load("technicians.json"):
        conn.execute(
            "INSERT OR REPLACE INTO technicians VALUES (?,?,?,?)",
            (t["id"], t["name"], t["skills"], t["whatsapp"]),
        )
    conn.commit()


def rows_to_dicts(rows) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]
