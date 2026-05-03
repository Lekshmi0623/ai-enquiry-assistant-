"""
database.py – SQLite-based lead management
Handles: create, read, update leads + follow-up scheduling
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from config import DB_PATH, MAX_FOLLOW_UPS, FOLLOW_UP_DELAY_HOURS, FOLLOW_UP_REMINDER_DAYS


def get_conn():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS leads (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            phone           TEXT UNIQUE NOT NULL,
            name            TEXT,
            email           TEXT,
            interested_in   TEXT,          -- JSON list of course IDs
            stage           TEXT DEFAULT 'new',
                                           -- new | engaged | hot | enrolled | cold
            follow_up_count INTEGER DEFAULT 0,
            next_follow_up  TEXT,          -- ISO datetime
            last_contact    TEXT,          -- ISO datetime
            notes           TEXT,
            created_at      TEXT DEFAULT (datetime('now')),
            updated_at      TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            phone       TEXT NOT NULL,
            direction   TEXT NOT NULL,     -- inbound | outbound
            body        TEXT NOT NULL,
            timestamp   TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS follow_up_queue (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            phone           TEXT NOT NULL,
            message         TEXT NOT NULL,
            scheduled_at    TEXT NOT NULL,
            sent            INTEGER DEFAULT 0,
            sent_at         TEXT
        );
    """)
    conn.commit()
    conn.close()
    print("✅  Database initialised.")


# ─── Lead helpers ─────────────────────────────────────────────────────────────

def upsert_lead(phone: str, **kwargs) -> dict:
    """Insert or update a lead record."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM leads WHERE phone=?", (phone,)).fetchone()

    kwargs["updated_at"] = datetime.now().isoformat()

    if "interested_in" in kwargs and isinstance(kwargs["interested_in"], list):
        kwargs["interested_in"] = json.dumps(kwargs["interested_in"])

    if row is None:
        kwargs.setdefault("last_contact", datetime.now().isoformat())
        kwargs.setdefault(
            "next_follow_up",
            (datetime.now() + timedelta(hours=FOLLOW_UP_DELAY_HOURS)).isoformat(),
        )
        cols = ", ".join(["phone"] + list(kwargs.keys()))
        placeholders = ", ".join(["?"] * (1 + len(kwargs)))
        conn.execute(
            f"INSERT INTO leads ({cols}) VALUES ({placeholders})",
            [phone] + list(kwargs.values()),
        )
    else:
        sets = ", ".join(f"{k}=?" for k in kwargs)
        conn.execute(
            f"UPDATE leads SET {sets} WHERE phone=?",
            list(kwargs.values()) + [phone],
        )

    conn.commit()
    lead = conn.execute("SELECT * FROM leads WHERE phone=?", (phone,)).fetchone()
    conn.close()
    return dict(lead)


def get_lead(phone: str) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM leads WHERE phone=?", (phone,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_leads() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_lead_stage(phone: str, stage: str):
    upsert_lead(phone, stage=stage, last_contact=datetime.now().isoformat())


def add_interest(phone: str, course_id: str):
    lead = get_lead(phone)
    if lead:
        interests = json.loads(lead.get("interested_in") or "[]")
        if course_id not in interests:
            interests.append(course_id)
        upsert_lead(phone, interested_in=interests)


# ─── Message log ──────────────────────────────────────────────────────────────

def log_message(phone: str, direction: str, body: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO messages (phone, direction, body) VALUES (?,?,?)",
        (phone, direction, body),
    )
    conn.commit()
    conn.close()


def get_conversation(phone: str, limit: int = 20) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM messages WHERE phone=? ORDER BY timestamp DESC LIMIT ?",
        (phone, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]


# ─── Follow-up queue ──────────────────────────────────────────────────────────

def schedule_follow_up(phone: str, message: str, delay_hours: float = FOLLOW_UP_DELAY_HOURS):
    scheduled = (datetime.now() + timedelta(hours=delay_hours)).isoformat()
    conn = get_conn()
    conn.execute(
        "INSERT INTO follow_up_queue (phone, message, scheduled_at) VALUES (?,?,?)",
        (phone, message, scheduled),
    )
    conn.commit()
    conn.close()


def get_pending_follow_ups() -> list[dict]:
    now = datetime.now().isoformat()
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM follow_up_queue WHERE sent=0 AND scheduled_at<=?", (now,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_follow_up_sent(fup_id: int):
    conn = get_conn()
    conn.execute(
        "UPDATE follow_up_queue SET sent=1, sent_at=? WHERE id=?",
        (datetime.now().isoformat(), fup_id),
    )
    conn.commit()
    conn.close()


def leads_needing_follow_up() -> list[dict]:
    """Return leads whose next_follow_up time has passed and haven't exceeded max."""
    now = datetime.now().isoformat()
    conn = get_conn()
    rows = conn.execute(
        """SELECT * FROM leads
           WHERE next_follow_up <= ?
             AND follow_up_count < ?
             AND stage NOT IN ('enrolled','cold')""",
        (now, MAX_FOLLOW_UPS),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def bump_follow_up(phone: str):
    lead = get_lead(phone)
    if not lead:
        return
    count = (lead.get("follow_up_count") or 0) + 1
    next_fu = (datetime.now() + timedelta(days=FOLLOW_UP_REMINDER_DAYS)).isoformat()
    upsert_lead(phone, follow_up_count=count, next_follow_up=next_fu, last_contact=datetime.now().isoformat())
