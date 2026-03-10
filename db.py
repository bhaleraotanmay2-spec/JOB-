"""SQLite database module for tracking finance job applications."""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "applications.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                company     TEXT    NOT NULL,
                role        TEXT    NOT NULL,
                job_desc    TEXT    NOT NULL,
                resume      TEXT,
                cover_letter TEXT,
                status      TEXT    NOT NULL DEFAULT 'draft',
                notes       TEXT,
                applied_at  TEXT,
                created_at  TEXT    NOT NULL
            )
        """)
        conn.commit()


def add_application(company: str, role: str, job_desc: str) -> int:
    """Insert a new application and return its ID."""
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO applications (company, role, job_desc, status, created_at)
            VALUES (?, ?, ?, 'draft', ?)
            """,
            (company, role, job_desc, now),
        )
        conn.commit()
        return cursor.lastrowid


def save_resume(app_id: int, resume: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE applications SET resume = ? WHERE id = ?",
            (resume, app_id),
        )
        conn.commit()


def save_cover_letter(app_id: int, cover_letter: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE applications SET cover_letter = ? WHERE id = ?",
            (cover_letter, app_id),
        )
        conn.commit()


def update_status(app_id: int, status: str) -> None:
    """Status values: draft, applied, interview, offer, rejected, withdrawn."""
    applied_at = None
    if status == "applied":
        applied_at = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        if applied_at:
            conn.execute(
                "UPDATE applications SET status = ?, applied_at = ? WHERE id = ?",
                (status, applied_at, app_id),
            )
        else:
            conn.execute(
                "UPDATE applications SET status = ? WHERE id = ?",
                (status, app_id),
            )
        conn.commit()


def update_notes(app_id: int, notes: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE applications SET notes = ? WHERE id = ?",
            (notes, app_id),
        )
        conn.commit()


def list_applications(status_filter: str | None = None) -> list[sqlite3.Row]:
    with get_connection() as conn:
        if status_filter:
            return conn.execute(
                "SELECT * FROM applications WHERE status = ? ORDER BY created_at DESC",
                (status_filter,),
            ).fetchall()
        return conn.execute(
            "SELECT * FROM applications ORDER BY created_at DESC"
        ).fetchall()


def get_application(app_id: int) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM applications WHERE id = ?", (app_id,)
        ).fetchone()


def delete_application(app_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
        conn.commit()
