"""Import a complete local catalog snapshot, without any network requests."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import math
from pathlib import Path

import psycopg

from backend.app.catalog import DATA_DIR
from .connection import connect
from .migrate import apply_migrations

NUMERIC_COLUMNS = ("pl_rade", "pl_insol", "pl_orbsmax", "st_lum", "st_teff", "pl_eqt")


def parse_snapshot(raw: bytes) -> list[tuple]:
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")), strict=True)
    if len(reader.fieldnames or []) != len(set(reader.fieldnames or [])):
        raise ValueError("Duplicate CSV headers")
    required = {"pl_name", *NUMERIC_COLUMNS}
    missing = required - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    seen = set()
    records = []
    for line, row in enumerate(reader, 2):
        if None in row or any(row[key] is None for key in required):
            raise ValueError(f"Malformed row at line {line}")
        name = row["pl_name"].strip()
        if not name or name in seen:
            raise ValueError(f"Missing or duplicate planet name at line {line}: {name!r}")
        seen.add(name)

        values = []
        for key in NUMERIC_COLUMNS:
            text = row[key].strip()
            value = float(text) if text else None
            if value is not None:
                if not math.isfinite(value):
                    raise ValueError(f"Nonfinite {key} at line {line}")
                if key != "st_lum" and (value < 0 or (value == 0 and key != "pl_insol")):
                    raise ValueError(f"Invalid {key} at line {line}")
            values.append(value)

        # Optional explicit host name; no guessing from planet names.
        host = (row.get("hostname") or "").strip() or None
        records.append((name, host, *values))
    if not records:
        raise ValueError("Cannot import an empty catalog")
    return records


def import_snapshot(conn: psycopg.Connection, path: Path) -> str:
    return import_snapshot_bytes(conn, path.read_bytes(), path.name)


def import_snapshot_bytes(conn: psycopg.Connection, raw: bytes, source_name: str) -> str:
    snapshot_id = sha256(raw).hexdigest()
    records = parse_snapshot(raw)

    with conn.transaction():
        # Serialize identical snapshot imports. No reader can see a partial batch.
        conn.execute("SELECT pg_advisory_xact_lock(81234002)")
        inserted = conn.execute("""
            INSERT INTO catalog_snapshots (snapshot_id, source_name, row_count)
            VALUES (%s, %s, %s)
            ON CONFLICT (snapshot_id) DO NOTHING
            RETURNING snapshot_id
        """, (snapshot_id, source_name, len(records))).fetchone()

        if inserted:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO planets (pl_name) VALUES (%s) ON CONFLICT DO NOTHING",
                    [(row[0],) for row in records],
                )
                hosts = sorted({row[1] for row in records if row[1] is not None})
                if hosts:
                    cur.executemany(
                        "INSERT INTO host_stars (host_name) VALUES (%s) ON CONFLICT DO NOTHING",
                        [(host,) for host in hosts],
                    )
                cur.executemany("""
                    INSERT INTO planetary_measurements
                        (snapshot_id, pl_name, host_name, pl_rade, pl_insol, pl_orbsmax,
                         st_lum, st_teff, pl_eqt)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, [(snapshot_id, *row) for row in records])

        count = conn.execute(
            "SELECT count(*) FROM planetary_measurements WHERE snapshot_id = %s",
            (snapshot_id,),
        ).fetchone()[0]
        if count != len(records):
            raise RuntimeError(f"Snapshot row count mismatch: expected {len(records)}, got {count}")

    return snapshot_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DATA_DIR / "exoplanets.csv")
    args = parser.parse_args()
    with connect() as conn:
        apply_migrations(conn)
        print("Imported snapshot:", import_snapshot(conn, args.csv))


if __name__ == "__main__":
    main()
