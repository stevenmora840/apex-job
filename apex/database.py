"""
SQLite database layer — schema, connection, and all CRUD operations.
DB file lives at data/apex_job.db
"""

import sqlite3
import json
import hashlib
import os
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "apex_job.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript("""
        -- ── Jobs ──────────────────────────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS jobs (
            id              TEXT PRIMARY KEY,
            title           TEXT NOT NULL,
            company         TEXT NOT NULL,
            location        TEXT,
            salary_min      INTEGER,
            salary_max      INTEGER,
            salary_text     TEXT,
            description     TEXT,
            url             TEXT,
            source          TEXT,
            requires_clearance INTEGER DEFAULT 0,
            remote          INTEGER DEFAULT 0,
            posted_date     TEXT,
            discovered_at   TEXT DEFAULT (datetime('now')),
            match_score     INTEGER,
            match_rationale TEXT,
            strengths       TEXT,
            gaps            TEXT,
            action          TEXT,
            status          TEXT DEFAULT 'discovered',
            resume_variant  TEXT,
            applied_at      TEXT,
            last_updated    TEXT DEFAULT (datetime('now'))
        );

        -- ── Companies ─────────────────────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS companies (
            id              TEXT PRIMARY KEY,
            name            TEXT NOT NULL,
            domain          TEXT,
            industry        TEXT,
            size            TEXT,
            funding_stage   TEXT,
            glassdoor_rating REAL,
            growth_score    INTEGER,
            health_score    INTEGER,
            news_sentiment  TEXT,
            notes           TEXT,
            watchlist       INTEGER DEFAULT 0,
            last_updated    TEXT DEFAULT (datetime('now'))
        );

        -- ── Applications ──────────────────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS applications (
            id              TEXT PRIMARY KEY,
            job_id          TEXT NOT NULL,
            cover_letter    TEXT,
            cover_letter_variant TEXT,
            resume_variant  TEXT,
            applied_at      TEXT DEFAULT (datetime('now')),
            method          TEXT,
            follow_up_1_sent TEXT,
            follow_up_2_sent TEXT,
            status          TEXT DEFAULT 'applied',
            response_received TEXT,
            notes           TEXT,
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        );

        -- ── Interview Prep Packages ───────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS interview_prep (
            id              TEXT PRIMARY KEY,
            job_id          TEXT NOT NULL,
            company_brief   TEXT,
            questions       TEXT,
            talking_points  TEXT,
            salary_intel    TEXT,
            created_at      TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        );

        -- ── Outcomes (feedback loop) ──────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS outcomes (
            id              TEXT PRIMARY KEY,
            job_id          TEXT NOT NULL,
            application_id  TEXT,
            outcome         TEXT,
            outcome_date    TEXT,
            notes           TEXT,
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        );

        -- ── Settings ──────────────────────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS settings (
            key     TEXT PRIMARY KEY,
            value   TEXT
        );

        -- ── Cover Letter A/B Tests ────────────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS cover_letter_variants (
            id              TEXT PRIMARY KEY,
            variant_name    TEXT,
            template        TEXT,
            applications    INTEGER DEFAULT 0,
            responses       INTEGER DEFAULT 0,
            response_rate   REAL DEFAULT 0.0,
            active          INTEGER DEFAULT 1
        );

        -- ── Indexes ───────────────────────────────────────────────────────────────
        CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
        CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(match_score);
        CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source);
        CREATE INDEX IF NOT EXISTS idx_applications_job ON applications(job_id);
        CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
        """)
    _seed_settings()
    _seed_watchlist_companies()


def _seed_settings() -> None:
    settings_path = Path(__file__).parent.parent / "config" / "settings.json"
    if not settings_path.exists():
        return
    with open(settings_path) as f:
        config = json.load(f)
    with get_connection() as conn:
        flat = _flatten(config)
        for key, val in flat.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, json.dumps(val))
            )


def _seed_watchlist_companies() -> None:
    watchlist_path = Path(__file__).parent.parent / "config" / "watchlist.json"
    if not watchlist_path.exists():
        return
    with open(watchlist_path) as f:
        data = json.load(f)
    with get_connection() as conn:
        for c in data.get("priority_companies", []):
            cid = hashlib.md5(c["name"].lower().encode()).hexdigest()[:12]
            conn.execute("""
                INSERT OR IGNORE INTO companies
                    (id, name, domain, industry, notes, watchlist, growth_score)
                VALUES (?, ?, ?, ?, ?, 1, ?)
            """, (
                cid, c["name"], c.get("domain"), c.get("industry"),
                c.get("notes", ""), c.get("tier", 3) == 1 and 90 or 70
            ))


def _flatten(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(_flatten(v, key))
        else:
            out[key] = v
    return out


# ── Job CRUD ──────────────────────────────────────────────────────────────────

def job_fingerprint(title: str, company: str, location: str = "") -> str:
    raw = f"{title.lower().strip()}|{company.lower().strip()}|{location.lower().strip()}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def upsert_job(job: dict) -> bool:
    """Insert job if not seen before. Returns True if new."""
    jid = job.get("id") or job_fingerprint(
        job["title"], job["company"], job.get("location", "")
    )
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM jobs WHERE id=?", (jid,)).fetchone()
        if existing:
            return False
        conn.execute("""
            INSERT INTO jobs (id, title, company, location, salary_min, salary_max,
                salary_text, description, url, source, requires_clearance, remote,
                posted_date, status)
            VALUES (:id, :title, :company, :location, :salary_min, :salary_max,
                :salary_text, :description, :url, :source, :requires_clearance,
                :remote, :posted_date, 'discovered')
        """, {
            "id": jid,
            "title": job["title"],
            "company": job["company"],
            "location": job.get("location", ""),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "salary_text": job.get("salary_text", ""),
            "description": job.get("description", ""),
            "url": job.get("url", ""),
            "source": job.get("source", "unknown"),
            "requires_clearance": int(job.get("requires_clearance", False)),
            "remote": int(job.get("remote", False)),
            "posted_date": job.get("posted_date", ""),
        })
        return True


def get_unscored_jobs(limit: int = 50) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM jobs
            WHERE match_score IS NULL AND status = 'discovered'
            ORDER BY discovered_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def update_job_score(job_id: str, score: int, rationale: str,
                     strengths: list, gaps: list, action: str) -> None:
    status = {
        "auto_apply": "queued",
        "review": "queued",
        "stretch": "queued",
        "skip": "skipped"
    }.get(action, "queued")
    with get_connection() as conn:
        conn.execute("""
            UPDATE jobs SET
                match_score=?, match_rationale=?, strengths=?, gaps=?,
                action=?, status=?, last_updated=datetime('now')
            WHERE id=?
        """, (score, rationale, json.dumps(strengths), json.dumps(gaps),
              action, status, job_id))


def get_queue(limit: int = 50) -> list[dict]:
    """Jobs in the review queue (scored, not yet applied)."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT j.*, c.growth_score, c.health_score, c.glassdoor_rating
            FROM jobs j
            LEFT JOIN companies c ON lower(c.name) = lower(j.company)
            WHERE j.status = 'queued'
            ORDER BY j.match_score DESC, j.discovered_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_pipeline(status_filter: Optional[str] = None) -> list[dict]:
    with get_connection() as conn:
        if status_filter:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status=? ORDER BY last_updated DESC",
                (status_filter,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status != 'skipped' ORDER BY last_updated DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def update_job_status(job_id: str, status: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE jobs SET status=?, last_updated=datetime('now') WHERE id=?",
            (status, job_id)
        )


def skip_job(job_id: str) -> None:
    update_job_status(job_id, "skipped")


# ── Application CRUD ──────────────────────────────────────────────────────────

def create_application(job_id: str, cover_letter: str,
                       resume_variant: str, method: str,
                       cover_letter_variant: str = "defense_analytics") -> str:
    aid = hashlib.md5(f"{job_id}{datetime.now().isoformat()}".encode()).hexdigest()[:16]
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO applications
                (id, job_id, cover_letter, cover_letter_variant, resume_variant, method)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (aid, job_id, cover_letter, cover_letter_variant, resume_variant, method))
        conn.execute(
            "UPDATE jobs SET status='applied', applied_at=datetime('now'), "
            "resume_variant=?, last_updated=datetime('now') WHERE id=?",
            (resume_variant, job_id)
        )
    return aid


def get_applications_due_followup(day: int = 1) -> list[dict]:
    col = "follow_up_1_sent" if day == 1 else "follow_up_2_sent"
    days = 5 if day == 1 else 10
    with get_connection() as conn:
        rows = conn.execute(f"""
            SELECT a.*, j.title, j.company, j.url
            FROM applications a
            JOIN jobs j ON a.job_id = j.id
            WHERE a.{col} IS NULL
              AND a.status = 'applied'
              AND julianday('now') - julianday(a.applied_at) >= ?
        """, (days,)).fetchall()
    return [dict(r) for r in rows]


def mark_followup_sent(application_id: str, day: int) -> None:
    col = "follow_up_1_sent" if day == 1 else "follow_up_2_sent"
    with get_connection() as conn:
        conn.execute(
            f"UPDATE applications SET {col}=datetime('now') WHERE id=?",
            (application_id,)
        )


# ── Settings CRUD ─────────────────────────────────────────────────────────────

def get_setting(key: str, default=None):
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row["value"])
    except Exception:
        return row["value"]


def set_setting(key: str, value) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, json.dumps(value))
        )


# ── Stats for Performance Tracker ────────────────────────────────────────────

def get_stats() -> dict:
    with get_connection() as conn:
        totals = dict(conn.execute("""
            SELECT
                COUNT(*) as total_discovered,
                SUM(CASE WHEN status NOT IN ('discovered','skipped') THEN 1 ELSE 0 END) as total_matched,
                SUM(CASE WHEN status IN ('applied','responded','interview','offer','rejected') THEN 1 ELSE 0 END) as total_applied,
                SUM(CASE WHEN status IN ('responded','interview','offer') THEN 1 ELSE 0 END) as total_responded,
                SUM(CASE WHEN status = 'interview' THEN 1 ELSE 0 END) as total_interview,
                SUM(CASE WHEN status = 'offer' THEN 1 ELSE 0 END) as total_offer,
                AVG(CASE WHEN salary_min IS NOT NULL THEN salary_min ELSE NULL END) as avg_salary_min,
                AVG(CASE WHEN salary_max IS NOT NULL THEN salary_max ELSE NULL END) as avg_salary_max
            FROM jobs
        """).fetchone())

        by_source = conn.execute("""
            SELECT source,
                COUNT(*) as total,
                SUM(CASE WHEN status IN ('applied','responded','interview','offer') THEN 1 ELSE 0 END) as applied,
                SUM(CASE WHEN status IN ('responded','interview','offer') THEN 1 ELSE 0 END) as responded
            FROM jobs
            WHERE status != 'discovered'
            GROUP BY source
            ORDER BY responded DESC
        """).fetchall()

        by_role = conn.execute("""
            SELECT
                CASE
                    WHEN lower(title) LIKE '%analytics engineer%' THEN 'Analytics Engineer'
                    WHEN lower(title) LIKE '%data engineer%' THEN 'Data Engineer'
                    WHEN lower(title) LIKE '%senior data analyst%' THEN 'Senior Data Analyst'
                    WHEN lower(title) LIKE '%data analyst%' THEN 'Data Analyst'
                    WHEN lower(title) LIKE '%mechanical engineer%' THEN 'Mechanical Engineer'
                    WHEN lower(title) LIKE '%systems engineer%' THEN 'Systems Engineer'
                    ELSE 'Other'
                END as role_type,
                COUNT(*) as applied,
                SUM(CASE WHEN status IN ('responded','interview','offer') THEN 1 ELSE 0 END) as responded
            FROM jobs
            WHERE status IN ('applied','responded','interview','offer','rejected')
            GROUP BY role_type
            ORDER BY responded DESC
        """).fetchall()

        daily_apps = conn.execute("""
            SELECT date(applied_at) as day, COUNT(*) as count
            FROM jobs
            WHERE applied_at IS NOT NULL
            GROUP BY day
            ORDER BY day DESC
            LIMIT 30
        """).fetchall()

        skill_gaps = conn.execute("""
            SELECT gaps FROM jobs
            WHERE match_score BETWEEN 60 AND 74
              AND gaps IS NOT NULL
        """).fetchall()

    gap_counts = {}
    for row in skill_gaps:
        try:
            gaps = json.loads(row["gaps"])
            for g in gaps:
                gap_counts[g] = gap_counts.get(g, 0) + 1
        except Exception:
            pass
    top_gaps = sorted(gap_counts.items(), key=lambda x: x[1], reverse=True)[:8]

    return {
        **totals,
        "by_source": [dict(r) for r in by_source],
        "by_role": [dict(r) for r in by_role],
        "daily_applications": [dict(r) for r in daily_apps],
        "skill_gaps": [{"skill": k, "count": v} for k, v in top_gaps],
        "response_rate": round(
            (totals["total_responded"] or 0) / max(totals["total_applied"] or 1, 1) * 100, 1
        )
    }
