"""
SQLite database layer — schema, initialization, and CRUD helpers.
All access is synchronous (sqlite3 built-in). One connection per call.
"""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

DB_PATH = os.getenv("DB_PATH", "./finrag.db")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables if they don't exist. Call once on startup."""
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id  TEXT PRIMARY KEY,
                user_id     TEXT NOT NULL,
                title       TEXT NOT NULL DEFAULT 'New Chat',
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_user
                ON sessions(user_id, updated_at DESC);

            CREATE TABLE IF NOT EXISTS session_files (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  TEXT NOT NULL,
                filename    TEXT NOT NULL,
                file_size   INTEGER NOT NULL DEFAULT 0,
                chunks      INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_files_session
                ON session_files(session_id);

            CREATE TABLE IF NOT EXISTS session_summaries (
                session_id        TEXT PRIMARY KEY,
                summary           TEXT NOT NULL,
                doc_types         TEXT NOT NULL DEFAULT '[]',
                starter_questions TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  TEXT NOT NULL,
                role        TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content     TEXT NOT NULL,
                citations   TEXT NOT NULL DEFAULT '[]',
                is_error    INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session
                ON chat_messages(session_id, created_at);
        """)


# ── Session CRUD ───────────────────────────────────────────────────────────────

def create_session(session_id: str, user_id: str, title: str = "New Chat") -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO sessions (session_id, user_id, title) VALUES (?, ?, ?)",
            (session_id, user_id, title),
        )


def get_session(session_id: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
    return dict(row) if row else None


def list_sessions(user_id: str) -> list[dict]:
    """Return all sessions for a user, newest first, with file count."""
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT s.session_id, s.title, s.created_at, s.updated_at,
                   COUNT(f.id) AS file_count
            FROM sessions s
            LEFT JOIN session_files f ON f.session_id = s.session_id
            WHERE s.user_id = ?
            GROUP BY s.session_id
            ORDER BY s.updated_at DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def update_session_title(session_id: str, title: str) -> None:
    with get_db() as conn:
        conn.execute(
            "UPDATE sessions SET title = ?, updated_at = datetime('now') WHERE session_id = ?",
            (title, session_id),
        )


def touch_session(session_id: str) -> None:
    with get_db() as conn:
        conn.execute(
            "UPDATE sessions SET updated_at = datetime('now') WHERE session_id = ?",
            (session_id,),
        )


def delete_session_db(session_id: str) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))


# ── File CRUD ──────────────────────────────────────────────────────────────────

def add_file(session_id: str, filename: str, file_size: int, chunks: int) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO session_files (session_id, filename, file_size, chunks) VALUES (?, ?, ?, ?)",
            (session_id, filename, file_size, chunks),
        )


def get_files(session_id: str) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT filename, file_size, chunks FROM session_files WHERE session_id = ?",
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def count_files(session_id: str) -> int:
    with get_db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM session_files WHERE session_id = ?", (session_id,)
        ).fetchone()
    return row[0] if row else 0


# ── Summary CRUD ───────────────────────────────────────────────────────────────

def save_summary(session_id: str, summary: str, doc_types: list, starter_questions: list) -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO session_summaries (session_id, summary, doc_types, starter_questions)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                summary = excluded.summary,
                doc_types = excluded.doc_types,
                starter_questions = excluded.starter_questions
            """,
            (session_id, summary, json.dumps(doc_types), json.dumps(starter_questions)),
        )


def get_summary(session_id: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM session_summaries WHERE session_id = ?", (session_id,)
        ).fetchone()
    if not row:
        return None
    return {
        "summary": row["summary"],
        "doc_types": json.loads(row["doc_types"]),
        "starter_questions": json.loads(row["starter_questions"]),
    }


# ── Message CRUD ───────────────────────────────────────────────────────────────

def append_message(
    session_id: str,
    role: str,
    content: str,
    citations: list | None = None,
    is_error: bool = False,
) -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, citations, is_error)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, role, content, json.dumps(citations or []), int(is_error)),
        )
    touch_session(session_id)


def get_messages(session_id: str) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT role, content, citations, is_error, created_at
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY created_at ASC, id ASC
            """,
            (session_id,),
        ).fetchall()
    return [
        {
            "role": r["role"],
            "content": r["content"],
            "citations": json.loads(r["citations"]),
            "isError": bool(r["is_error"]),
        }
        for r in rows
    ]


def get_history_for_llm(session_id: str) -> list[dict]:
    """Return last 20 messages in OpenAI format (role + content only), most recent last."""
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT role, content FROM (
                SELECT role, content, created_at, id
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT 20
            ) ORDER BY created_at ASC, id ASC
            """,
            (session_id,),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]
