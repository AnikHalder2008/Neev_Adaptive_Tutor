"""SQLite persistence for Neev users, sessions, dynamic lesson plans, and attempts."""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent


def get_db_path() -> Path:
    custom = os.getenv("NEEV_DB_PATH", "").strip()
    return Path(custom) if custom else BASE_DIR / "neev.db"


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(get_db_path()), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                student_class TEXT NOT NULL,
                board TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS lesson_plan_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                priority_score INTEGER NOT NULL DEFAULT 50,
                status TEXT NOT NULL DEFAULT 'in_progress',
                last_mistake_reason TEXT NOT NULL DEFAULT '',
                attempts_count INTEGER NOT NULL DEFAULT 0,
                correct_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, subject, topic)
            );

            CREATE TABLE IF NOT EXISTS attempt_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                mode TEXT NOT NULL,
                subject TEXT NOT NULL,
                score INTEGER NOT NULL,
                total_marks INTEGER NOT NULL,
                accuracy REAL NOT NULL,
                mistake_summary TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS misconception_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                mistake_tag TEXT NOT NULL,
                why_wrong TEXT NOT NULL DEFAULT '',
                consecutive_correct INTEGER NOT NULL DEFAULT 0,
                mastered INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, subject, topic)
            );
            """
        )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_student_slug(name: str, email: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_") or "student"
    suffix = re.sub(r"[^a-zA-Z0-9]+", "", email.split("@")[0].lower())[:8]
    return f"{base[:24]}_{suffix}" if suffix else base[:32]


def create_user(
    *,
    name: str,
    email: str,
    password_hash: str,
    student_class: str,
    board: str,
    initial_topics: List[Dict[str, str]],
) -> Dict[str, Any]:
    now = _now_iso()
    norm_email = email.strip().lower()
    slug = make_student_slug(name, norm_email)

    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (norm_email,)).fetchone()
        if existing:
            raise ValueError("An account with this email already exists.")

        # Ensure student_id uniqueness
        candidate = slug
        counter = 1
        while conn.execute("SELECT id FROM users WHERE student_id = ?", (candidate,)).fetchone():
            counter += 1
            candidate = f"{slug}_{counter}"

        cur = conn.execute(
            """
            INSERT INTO users (student_id, name, email, password_hash, student_class, board, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (candidate, name.strip(), norm_email, password_hash, str(student_class), board, now),
        )
        user_id = cur.lastrowid

        for idx, item in enumerate(initial_topics):
            conn.execute(
                """
                INSERT OR IGNORE INTO lesson_plan_items
                    (user_id, subject, topic, priority_score, status, last_mistake_reason, updated_at)
                VALUES (?, ?, ?, ?, 'in_progress', '', ?)
                """,
                (user_id, item["subject"], item["topic"], max(20, 60 - idx * 4), now),
            )

        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row)


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def create_session(user_id: int, token: str, days_valid: int = 30) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=days_valid)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now.isoformat(), expires.isoformat()),
        )
    return {"token": token, "expires_at": expires.isoformat()}


def get_user_by_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.*, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        expires_at = datetime.fromisoformat(row["expires_at"])
        if expires_at < datetime.now(timezone.utc):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
        data = dict(row)
        data.pop("password_hash", None)
        return data


def delete_session(token: str) -> None:
    if not token:
        return
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def get_lesson_plan(user_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT subject, topic, priority_score, status, last_mistake_reason,
                   attempts_count, correct_count, updated_at
            FROM lesson_plan_items
            WHERE user_id = ?
            ORDER BY priority_score DESC, updated_at DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def update_lesson_plan_from_performance(
    user_id: int,
    topic_updates: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Re-prioritize lesson plan items after a Practice, PYQ, Quiz, Test, or Mock Test."""
    now = _now_iso()
    with get_conn() as conn:
        for upd in topic_updates:
            subject = upd["subject"]
            topic = upd["topic"]
            is_correct = bool(upd["is_correct"])
            mistake_reason = upd.get("mistake_reason", "") or ""

            row = conn.execute(
                """
                SELECT id, priority_score, attempts_count, correct_count
                FROM lesson_plan_items
                WHERE user_id = ? AND subject = ? AND topic = ?
                """,
                (user_id, subject, topic),
            ).fetchone()

            if not row:
                init_priority = 85 if not is_correct else 40
                init_status = "needs_remediation" if not is_correct else "progressing"
                conn.execute(
                    """
                    INSERT INTO lesson_plan_items
                        (user_id, subject, topic, priority_score, status, last_mistake_reason,
                         attempts_count, correct_count, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        user_id,
                        subject,
                        topic,
                        init_priority,
                        init_status,
                        mistake_reason if not is_correct else "",
                        1 if is_correct else 0,
                        now,
                    ),
                )
            else:
                attempts = row["attempts_count"] + 1
                corrects = row["correct_count"] + (1 if is_correct else 0)
                if not is_correct:
                    new_priority = min(100, max(75, row["priority_score"] + 20))
                    new_status = "needs_remediation"
                    reason_val = mistake_reason
                else:
                    new_priority = max(10, row["priority_score"] - 12)
                    acc = corrects / attempts
                    if attempts >= 2 and acc >= 0.75:
                        new_status = "mastered" if acc >= 0.9 and attempts >= 3 else "progressing"
                    else:
                        new_status = "in_progress"
                    reason_val = "" if new_status in ("progressing", "mastered") else ""

                conn.execute(
                    """
                    UPDATE lesson_plan_items
                    SET priority_score = ?, status = ?,
                        last_mistake_reason = CASE WHEN ? != '' THEN ? ELSE last_mistake_reason END,
                        attempts_count = ?, correct_count = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        new_priority,
                        new_status,
                        reason_val,
                        reason_val,
                        attempts,
                        corrects,
                        now,
                        row["id"],
                    ),
                )
    return get_lesson_plan(user_id)


def record_attempt(
    *,
    user_id: int,
    mode: str,
    subject: str,
    score: int,
    total_marks: int,
    accuracy: float,
    mistake_summary: str,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO attempt_history
                (user_id, mode, subject, score, total_marks, accuracy, mistake_summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, mode, subject, score, total_marks, accuracy, mistake_summary, _now_iso()),
        )


def get_recent_attempts(user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT mode, subject, score, total_marks, accuracy, mistake_summary, created_at
            FROM attempt_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def record_misconception_progress(
    *,
    user_id: int,
    subject: str,
    topic: str,
    is_correct: bool,
    mistake_tag: str = "",
    why_wrong: str = "",
) -> Dict[str, Any]:
    """Track consecutive correct answers per topic/misconception; 2 consecutive -> mastered."""
    now = _now_iso()
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id, mistake_tag, why_wrong, consecutive_correct, mastered
            FROM misconception_progress
            WHERE user_id = ? AND subject = ? AND topic = ?
            """,
            (user_id, subject, topic),
        ).fetchone()

        if not is_correct:
            if not row:
                conn.execute(
                    """
                    INSERT INTO misconception_progress
                        (user_id, subject, topic, mistake_tag, why_wrong, consecutive_correct, mastered, updated_at)
                    VALUES (?, ?, ?, ?, ?, 0, 0, ?)
                    """,
                    (user_id, subject, topic, mistake_tag, why_wrong, now),
                )
            else:
                conn.execute(
                    """
                    UPDATE misconception_progress
                    SET mistake_tag = ?, why_wrong = ?, consecutive_correct = 0, mastered = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (mistake_tag or row["mistake_tag"], why_wrong or row["why_wrong"], now, row["id"]),
                )
            return {"newly_mastered": False, "consecutive_correct": 0, "mistake_tag": mistake_tag}

        # Correct answer
        if not row:
            return {"newly_mastered": False, "consecutive_correct": 1, "mistake_tag": ""}

        new_streak = row["consecutive_correct"] + 1
        newly_mastered = (new_streak >= 2) and (row["mastered"] == 0)
        new_mastered = 1 if (new_streak >= 2 or row["mastered"] == 1) else 0
        conn.execute(
            """
            UPDATE misconception_progress
            SET consecutive_correct = ?, mastered = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_streak, new_mastered, now, row["id"]),
        )
        return {
            "newly_mastered": newly_mastered,
            "consecutive_correct": new_streak,
            "mistake_tag": row["mistake_tag"],
            "why_wrong": row["why_wrong"],
        }


def get_batch_misconceptions(
    student_class: Optional[str] = None,
    board: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Aggregate common misconceptions across students in a batch (grouped by reason/topic)."""
    with get_conn() as conn:
        query = """
            SELECT
                mp.subject,
                mp.topic,
                mp.mistake_tag,
                mp.why_wrong,
                COUNT(DISTINCT mp.user_id) AS student_count,
                SUM(CASE WHEN mp.mastered = 1 THEN 1 ELSE 0 END) AS mastered_count,
                u.student_class,
                u.board
            FROM misconception_progress mp
            JOIN users u ON u.id = mp.user_id
            WHERE mp.mistake_tag != ''
        """
        params: List[Any] = []
        if student_class:
            query += " AND u.student_class = ?"
            params.append(str(student_class))
        if board:
            query += " AND u.board = ?"
            params.append(board)
        query += """
            GROUP BY mp.subject, mp.topic, mp.mistake_tag, u.student_class, u.board
            ORDER BY student_count DESC, mp.subject ASC
        """
        rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(r) for r in rows]
