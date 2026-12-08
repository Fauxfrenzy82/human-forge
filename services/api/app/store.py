import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import APP_ENV, DATABASE_PATH
from .crypto import protect_text, unprotect_text

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
MAX_DATABASE_STORAGE_MB = int(os.getenv("MAX_DATABASE_STORAGE_MB", "700"))


def _is_postgres() -> bool:
    return bool(DATABASE_URL)


def _connect():
    if _is_postgres():
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, connect_timeout=10, row_factory=dict_row)
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def initialize_store():
    if APP_ENV == "production" and not _is_postgres():
        raise RuntimeError("DATABASE_URL is required in production; SQLite is not durable on ephemeral hosts.")
    with _connect() as conn:
        if _is_postgres():
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_created ON projects(created_at)")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS project_artifacts (
                    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    content BYTEA NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    PRIMARY KEY(project_id, name)
                )
            """)
        else:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_created ON projects(created_at)")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS project_artifacts (
                    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    content BLOB NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(project_id, name)
                )
            """)


def issue_project_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hashlib.sha256(token.encode()).hexdigest()


def save_project(project_id: str, token_hash: str, report: dict):
    now = datetime.now(timezone.utc)
    payload = protect_text(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
    with _connect() as conn:
        if _is_postgres():
            conn.execute(
                "INSERT INTO projects(project_id,token_hash,report_json,created_at,updated_at) VALUES(%s,%s,%s,%s,%s)",
                (project_id, token_hash, payload, now, now),
            )
        else:
            conn.execute(
                "INSERT INTO projects(project_id,token_hash,report_json,created_at,updated_at) VALUES(?,?,?,?,?)",
                (project_id, token_hash, payload, now.isoformat(), now.isoformat()),
            )


def save_artifact(project_id: str, name: str, content: bytes):
    now = datetime.now(timezone.utc)
    with _connect() as conn:
        if _is_postgres():
            used = conn.execute("SELECT pg_database_size(current_database()) AS bytes").fetchone()["bytes"]
            if used + len(content) > MAX_DATABASE_STORAGE_MB * 1024 * 1024:
                raise RuntimeError("HumanForge persistent storage quota reached; no partial artifact was saved.")
            conn.execute(
                """INSERT INTO project_artifacts(project_id,name,content,created_at)
                   VALUES(%s,%s,%s,%s)
                   ON CONFLICT(project_id,name) DO UPDATE SET content=EXCLUDED.content, created_at=EXCLUDED.created_at""",
                (project_id, name, content, now),
            )
        else:
            conn.execute(
                """INSERT INTO project_artifacts(project_id,name,content,created_at)
                   VALUES(?,?,?,?)
                   ON CONFLICT(project_id,name) DO UPDATE SET content=excluded.content, created_at=excluded.created_at""",
                (project_id, name, sqlite3.Binary(content), now.isoformat()),
            )


def get_artifact(project_id: str, name: str) -> bytes | None:
    with _connect() as conn:
        if _is_postgres():
            row = conn.execute(
                "SELECT content FROM project_artifacts WHERE project_id=%s AND name=%s",
                (project_id, name),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT content FROM project_artifacts WHERE project_id=? AND name=?",
                (project_id, name),
            ).fetchone()
    return bytes(row["content"]) if row else None


def get_project(project_id: str) -> dict | None:
    with _connect() as conn:
        if _is_postgres():
            row = conn.execute("SELECT report_json FROM projects WHERE project_id=%s", (project_id,)).fetchone()
        else:
            row = conn.execute("SELECT report_json FROM projects WHERE project_id=?", (project_id,)).fetchone()
    return json.loads(unprotect_text(row["report_json"])) if row else None


def authorize_project(project_id: str, token: str | None) -> bool:
    if not token:
        return False
    supplied = hashlib.sha256(token.encode()).hexdigest()
    with _connect() as conn:
        if _is_postgres():
            row = conn.execute("SELECT token_hash FROM projects WHERE project_id=%s", (project_id,)).fetchone()
        else:
            row = conn.execute("SELECT token_hash FROM projects WHERE project_id=?", (project_id,)).fetchone()
    return bool(row and secrets.compare_digest(row["token_hash"], supplied))


def delete_project(project_id: str) -> bool:
    with _connect() as conn:
        if _is_postgres():
            cur = conn.execute("DELETE FROM projects WHERE project_id=%s", (project_id,))
        else:
            cur = conn.execute("DELETE FROM projects WHERE project_id=?", (project_id,))
    return cur.rowcount > 0


def database_ready() -> bool:
    try:
        with _connect() as conn:
            conn.execute("SELECT 1").fetchone()
            if _is_postgres():
                conn.execute("SELECT 1 FROM project_artifacts LIMIT 1")
            else:
                conn.execute("SELECT 1 FROM project_artifacts LIMIT 1")
        return True
    except Exception:
        return False


def list_project_ids() -> list[str]:
    with _connect() as conn:
        if _is_postgres():
            rows = conn.execute("SELECT project_id FROM projects").fetchall()
        else:
            rows = conn.execute("SELECT project_id FROM projects").fetchall()
    return [row["project_id"] for row in rows]
