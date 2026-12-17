import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional

DB_PATH = "jobs_tracker.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_key TEXT UNIQUE,
                title TEXT NOT NULL,
                company TEXT,
                source TEXT,
                sector TEXT,
                location TEXT,
                salary TEXT,
                email TEXT,
                apply_url TEXT,
                how_to_apply TEXT,
                posted_date TEXT,
                summary TEXT,
                is_management INTEGER DEFAULT 0,
                role_category TEXT,
                match_score REAL DEFAULT 0.0,
                applied INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Not Applied',
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def upsert_jobs(jobs: List[Dict]) -> int:
    """Insert new jobs if not already present. Returns count of newly added jobs."""
    added = 0
    with get_conn() as conn:
        for job in jobs:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO jobs (
                    job_key, title, company, source, sector, location, salary,
                    email, apply_url, how_to_apply, posted_date, summary,
                    is_management, role_category, match_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.get("job_key"),
                    job.get("title"),
                    job.get("company", "Not Specified"),
                    job.get("source", "Web"),
                    job.get("sector", "Private"),
                    job.get("location", "India / Not Specified"),
                    job.get("salary", "Not Disclosed"),
                    job.get("email", ""),
                    job.get("apply_url", ""),
                    job.get("how_to_apply", "Apply via portal link"),
                    job.get("posted_date"),
                    job.get("summary", ""),
                    1 if job.get("is_management") else 0,
                    job.get("role_category", "General / Other"),
                    float(job.get("match_score", 0.0)),
                ),
            )
            if cur.rowcount > 0:
                added += 1
        conn.commit()
    return added


def fetch_jobs(
    days: int = 15,
    only_management: bool = False,
    status_filter: Optional[str] = None,
    sector_filter: Optional[str] = None,
    search_text: str = "",
) -> List[Dict]:
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    query = "SELECT * FROM jobs WHERE posted_date >= ?"
    params: list = [cutoff]

    if only_management:
        query += " AND is_management = 1"

    if status_filter and status_filter != "All":
        query += " AND status = ?"
        params.append(status_filter)

    if sector_filter and sector_filter != "All":
        query += " AND sector = ?"
        params.append(sector_filter)

    if search_text.strip():
        like = f"%{search_text.strip()}%"
        query += " AND (title LIKE ? OR company LIKE ? OR role_category LIKE ? OR location LIKE ? OR summary LIKE ?)"
        params.extend([like, like, like, like, like])

    query += " ORDER BY posted_date DESC, match_score DESC"

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def update_application(job_id: int, applied: bool, status: str, notes: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET applied = ?, status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (1 if applied else 0, status, notes, job_id),
        )
        conn.commit()