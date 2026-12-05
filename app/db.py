"""SQLite storage. Jobs are deduplicated by source and posting ID."""

import hashlib
import os
import sqlite3
from pathlib import Path

TRACKED_FIELDS = (
    "title",
    "company",
    "location",
    "description",
    "url",
    "sample_label",
    "feed_kind",
    "source_updated_at",
)

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "jobs.db"


def get_db_path() -> str:
    return os.environ.get("JOB_RADAR_DB", str(DEFAULT_DB_PATH))


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(get_db_path())
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                source TEXT NOT NULL,
                posting_id TEXT NOT NULL,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                url TEXT NOT NULL,
                sample_label TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                feed_kind TEXT NOT NULL DEFAULT 'sample',
                source_updated_at TEXT,
                PRIMARY KEY (source, posting_id)
            )
            """
        )
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(jobs)")
        }
        if "feed_kind" not in columns:
            connection.execute(
                "ALTER TABLE jobs ADD COLUMN feed_kind TEXT NOT NULL DEFAULT 'sample'"
            )
        if "source_updated_at" not in columns:
            connection.execute("ALTER TABLE jobs ADD COLUMN source_updated_at TEXT")


def fingerprint(job: dict) -> str:
    payload = "\n".join(_tracked_value(job, field) for field in TRACKED_FIELDS)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _tracked_value(job: dict, field: str) -> str:
    value = job.get(field)
    if value is None:
        return ""
    return str(value)


def import_jobs(jobs: list[dict]) -> dict[str, int]:
    counts = {"new": 0, "updated": 0, "unchanged": 0}
    with connect() as connection:
        for job in jobs:
            existing = connection.execute(
                """
                SELECT fingerprint
                FROM jobs
                WHERE source = ? AND posting_id = ?
                """,
                (job["source"], job["posting_id"]),
            ).fetchone()
            job_fingerprint = fingerprint(job)
            source_updated_at = job.get("source_updated_at") or None
            feed_kind = job.get("feed_kind") or "sample"
            if existing is None:
                connection.execute(
                    """
                    INSERT INTO jobs (
                        source, posting_id, title, company, location,
                        description, url, sample_label, fingerprint,
                        feed_kind, source_updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job["source"],
                        str(job["posting_id"]),
                        job["title"],
                        job["company"],
                        job["location"],
                        job["description"],
                        job["url"],
                        job.get("sample_label") or "",
                        job_fingerprint,
                        feed_kind,
                        source_updated_at,
                    ),
                )
                counts["new"] += 1
            elif existing["fingerprint"] != job_fingerprint:
                connection.execute(
                    """
                    UPDATE jobs
                    SET title = ?, company = ?, location = ?, description = ?,
                        url = ?, sample_label = ?, fingerprint = ?,
                        feed_kind = ?, source_updated_at = ?
                    WHERE source = ? AND posting_id = ?
                    """,
                    (
                        job["title"],
                        job["company"],
                        job["location"],
                        job["description"],
                        job["url"],
                        job.get("sample_label") or "",
                        job_fingerprint,
                        feed_kind,
                        source_updated_at,
                        job["source"],
                        str(job["posting_id"]),
                    ),
                )
                counts["updated"] += 1
            else:
                counts["unchanged"] += 1
    return counts


def list_jobs() -> list[dict]:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT source, posting_id, title, company, location,
                   description, url, sample_label, feed_kind, source_updated_at
            FROM jobs
            ORDER BY feed_kind, source, posting_id
            """
        ).fetchall()
    return [dict(row) for row in rows]
