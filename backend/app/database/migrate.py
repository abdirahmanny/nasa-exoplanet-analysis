"""Apply versioned SQL migrations atomically, recording their SHA-256 hashes."""

from hashlib import sha256
from pathlib import Path

import psycopg

from .connection import connect

MIGRATIONS = Path(__file__).resolve().parents[3] / "migrations"


def apply_migrations(conn: psycopg.Connection, directory: Path = MIGRATIONS) -> list[str]:
    applied = []
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise FileNotFoundError(f"No SQL migrations found in {directory}")

    with conn.transaction():
        # Serialize migrations in this database, including concurrent first runs.
        conn.execute("SELECT pg_advisory_xact_lock(81234001)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version text PRIMARY KEY,
                checksum text NOT NULL,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        recorded = dict(conn.execute("SELECT version, checksum FROM schema_migrations").fetchall())
        for path in files:
            raw = path.read_text(encoding="utf-8").encode("utf-8")
            checksum = sha256(raw).hexdigest()
            if path.name in recorded:
                if recorded[path.name] != checksum:
                    raise ValueError(f"Applied migration was modified: {path.name}")
                continue
            conn.execute(raw.decode("utf-8"))
            conn.execute(
                "INSERT INTO schema_migrations (version, checksum) VALUES (%s, %s)",
                (path.name, checksum),
            )
            applied.append(path.name)
    return applied


if __name__ == "__main__":
    with connect() as connection:
        print("Applied migrations:", apply_migrations(connection))
