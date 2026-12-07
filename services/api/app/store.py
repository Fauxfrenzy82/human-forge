import hashlib
import json
import secrets
import sqlite3
from datetime import datetime, timezone
from .config import DATABASE_PATH
from .crypto import protect_text, unprotect_text

def _connect():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def initialize_store():
    with _connect() as conn:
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

def issue_project_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hashlib.sha256(token.encode()).hexdigest()

def save_project(project_id: str, token_hash: str, report: dict):
    now = datetime.now(timezone.utc).isoformat()
    payload = protect_text(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
    with _connect() as conn:
        conn.execute("INSERT INTO projects(project_id,token_hash,report_json,created_at,updated_at) VALUES(?,?,?,?,?)",
                     (project_id, token_hash, payload, now, now))

def get_project(project_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT report_json FROM projects WHERE project_id=?", (project_id,)).fetchone()
    return json.loads(unprotect_text(row["report_json"])) if row else None

def authorize_project(project_id: str, token: str | None) -> bool:
    if not token:
        return False
    supplied = hashlib.sha256(token.encode()).hexdigest()
    with _connect() as conn:
        row = conn.execute("SELECT token_hash FROM projects WHERE project_id=?", (project_id,)).fetchone()
    return bool(row and secrets.compare_digest(row["token_hash"], supplied))

def delete_project(project_id: str) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM projects WHERE project_id=?", (project_id,))
    return cur.rowcount > 0

def database_ready() -> bool:
    try:
        with _connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False


def list_project_ids() -> list[str]:
    with _connect() as conn:
        rows = conn.execute("SELECT project_id FROM projects").fetchall()
    return [row["project_id"] for row in rows]
