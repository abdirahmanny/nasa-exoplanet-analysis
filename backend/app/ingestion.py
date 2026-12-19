"""Fetch, validate and publish complete NASA catalog snapshots; no API key needed."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import gzip
from io import StringIO
import json
import math
import os
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from uuid import uuid4

from psycopg.types.json import Jsonb

from .catalog import DATA_DIR
from .database.connection import connect
from .database.migrate import apply_migrations
from .database.seed import NUMERIC_COLUMNS, import_snapshot_bytes, parse_snapshot

ENDPOINT = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
DETAILS = (
    "pl_bmasse", "pl_bmassprov", "pl_orbper", "pl_orbeccen", "st_mass", "st_rad",
    "sy_dist", "ra", "dec", "disc_year", "discoverymethod",
    "pl_radeerr1", "pl_radeerr2", "pl_insolerr1", "pl_insolerr2",
    "pl_radelim", "pl_insollim",
)
COLUMNS = ("pl_name", "hostname", *NUMERIC_COLUMNS, *DETAILS)
QUERY = f"SELECT {','.join(COLUMNS)} FROM pscomppars ORDER BY pl_name"
COUNT_QUERY = "SELECT COUNT(*) AS total FROM pscomppars"
MAX_BYTES = 16 * 1024 * 1024
HISTORY_LIMIT = 30


def now():
    return datetime.now(timezone.utc)


def request_csv(query, *, opener=urlopen, sleep=time.sleep):
    url = ENDPOINT + "?" + urlencode({"query": query, "format": "csv"})
    for attempt in range(3):
        try:
            with opener(url, timeout=30) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("NASA response exceeds size limit")
            return raw
        except HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def detail_value(key, raw):
    if not raw:
        return None
    if key in ("pl_bmassprov", "discoverymethod"):
        return raw
    if key in ("disc_year", "pl_radelim", "pl_insollim"):
        value = int(raw)
        if (key == "disc_year" and value <= 0) or (key != "disc_year" and value not in (-1, 0, 1)):
            raise ValueError(f"Invalid {key}")
        return value
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError(f"Nonfinite {key}")
    bounds = {"pl_orbeccen": (0, 1), "ra": (0, 360), "dec": (-90, 90)}
    if key in bounds:
        low, high = bounds[key]
        valid = low <= value <= high
    elif key.endswith("err1") or key == "sy_dist":
        valid = value >= 0
    elif key.endswith("err2"):
        valid = value <= 0
    else:
        valid = value > 0
    if not valid:
        raise ValueError(f"Invalid {key}: {value}")
    return value


def validate(raw, expected_count, previous_count):
    """Normalize order and whitespace, preserve source values and NULLs."""
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")), strict=True)
    if len(reader.fieldnames or []) != len(COLUMNS) or set(reader.fieldnames or []) != set(COLUMNS):
        raise ValueError("Unexpected NASA CSV schema")
    rows = []
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("Malformed NASA CSV row")
        rows.append({k: v.strip() for k, v in row.items()})
    if len(rows) != expected_count:
        raise ValueError(f"Incomplete catalog: received {len(rows)}, expected {expected_count}")
    if len(rows) < 0.9 * previous_count:
        raise ValueError("Catalog declined more than 10%; manual review required")
    rows.sort(key=lambda row: row["pl_name"])
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    canonical = buffer.getvalue().encode("utf-8")
    records = parse_snapshot(canonical)
    if any(row[1] is None for row in records):
        raise ValueError("Missing explicit NASA host name")
    details = [(row["pl_name"], *(detail_value(key, row[key]) for key in DETAILS)) for row in rows]
    quality = {
        "rows": len(rows),
        "unique_hosts": len({row["hostname"] for row in rows}),
        "missing": {k: sum(not row[k] for row in rows) for k in COLUMNS[2:]},
        "screenable": sum(row[2] is not None and row[3] is not None for row in records),
        "zero_insolation": sum(row[3] == 0 for row in records),
    }
    return canonical, details, quality


def fetch_catalog(previous_count, *, fetch=request_csv):
    count_rows = list(csv.DictReader(StringIO(fetch(COUNT_QUERY).decode("utf-8-sig"))))
    if len(count_rows) != 1 or set(count_rows[0]) != {"total"}:
        raise ValueError("Unexpected NASA count result")
    total = int(count_rows[0]["total"])
    if total <= 0:
        raise ValueError("Invalid NASA count")
    return validate(fetch(QUERY), total, previous_count)


def write_json(path, content, *, compress=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
        try:
            raw = (json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
            file.write(gzip.compress(raw, mtime=0) if compress else raw)
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def load_published(path):
    with gzip.open(path, "rb") as file:
        raw_json = file.read(2 * MAX_BYTES + 1)
    if len(raw_json) > 2 * MAX_BYTES:
        raise ValueError("Published catalog exceeds size limit")
    envelope = json.loads(raw_json)
    if envelope.get("schema_version") != 1 or envelope.get("query") != QUERY:
        raise ValueError("Unsupported published catalog format")
    raw = envelope["catalog_csv"].encode("utf-8")
    if sha256(raw).hexdigest() != envelope["snapshot_id"]:
        raise ValueError("Published catalog checksum mismatch")
    canonical, details, quality = validate(raw, envelope["quality"]["rows"], 0)
    if canonical != raw or quality != envelope["quality"]:
        raise ValueError("Published catalog metadata mismatch")
    return envelope, raw, details


def store_catalog(conn, raw, details):
    snapshot_id = import_snapshot_bytes(conn, raw, "NASA PSCompPars")
    columns = ",".join(("snapshot_id", "pl_name", *DETAILS))
    placeholders = ",".join(["%s"] * (len(DETAILS) + 2))
    with conn.cursor() as cursor:
        cursor.executemany(
            f"INSERT INTO planetary_details ({columns}) VALUES ({placeholders}) ON CONFLICT DO NOTHING",
            [(snapshot_id, *row) for row in details],
        )
    count = conn.execute("SELECT count(*) FROM planetary_details WHERE snapshot_id = %s",
                         (snapshot_id,)).fetchone()[0]
    if count != len(details):
        raise RuntimeError("Planetary detail count mismatch")
    return snapshot_id


def log_run(conn, run_id, started, status, snapshot_id=None, quality=None, error=None):
    conn.execute("""
        INSERT INTO ingestion_runs
        (run_id, source_query, started_at, finished_at, status, snapshot_id, quality, error)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (run_id, QUERY, started, now(), status, snapshot_id,
          Jsonb(quality) if quality is not None else None, error))


def refresh(conn, output, baseline_count, *, fetch=request_csv):
    """Serialize refreshes and never replace the last publication on failed retrieval/import."""
    output = Path(output)
    snapshot_path = output / "snapshot.json.gz"
    history_path = output / "runs.json"
    # Session lock covers both database transaction and atomic file publication.
    conn.execute("SELECT pg_advisory_lock(81234003)")
    try:
        previous_count = baseline_count
        if snapshot_path.exists():
            envelope, raw, details = load_published(snapshot_path)
            with conn.transaction():
                store_catalog(conn, raw, details)
            previous_count = max(previous_count, envelope["quality"]["rows"])
        history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
        run_id, started = uuid4(), now()
        run = {"run_id": str(run_id), "started_at": started.isoformat()}
        committed = False
        try:
            raw, details, quality = fetch_catalog(previous_count, fetch=fetch)
            with conn.transaction():
                snapshot_id = store_catalog(conn, raw, details)
                log_run(conn, run_id, started, "success", snapshot_id, quality)
            committed = True
            envelope = {"schema_version": 1, "source": ENDPOINT, "query": QUERY,
                        "snapshot_id": snapshot_id, "fetched_at": now().isoformat(),
                        "quality": quality, "catalog_csv": raw.decode("utf-8")}
            write_json(snapshot_path, envelope, compress=True)
            run.update(status="success", snapshot_id=snapshot_id, quality=quality)
        except Exception as exc:
            # Record a bounded diagnostic; never log request credentials or database DSNs.
            error = f"{type(exc).__name__}: {exc}"[:500] if isinstance(exc, (ValueError, HTTPError, URLError, TimeoutError)) else type(exc).__name__
            status = "publication_failed" if committed else "failed"
            if not committed:
                log_run(conn, run_id, started, "failed", error=error)
            run.update(status=status, error=error)
            raise
        finally:
            run["finished_at"] = now().isoformat()
            write_json(history_path, [*history, run][-HISTORY_LIMIT:])
        return envelope
    finally:
        conn.execute("SELECT pg_advisory_unlock(81234003)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA_DIR / "published")
    args = parser.parse_args()
    baseline_count = len(parse_snapshot((DATA_DIR / "exoplanets.csv").read_bytes()))
    with connect() as conn:
        apply_migrations(conn)
        envelope = refresh(conn, args.output, baseline_count)
        print(f"Published {envelope['quality']['rows']} planets: {envelope['snapshot_id']}")


if __name__ == "__main__":
    main()
