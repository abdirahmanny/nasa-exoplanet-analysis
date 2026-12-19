"""Deterministic HTTP simulation and real PostgreSQL refresh tests."""

import csv
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from uuid import uuid4

from psycopg import sql

from backend.app.ingestion import (
    COLUMNS, COUNT_QUERY, QUERY, fetch_catalog, load_published, refresh,
    request_csv, validate, write_json,
)
from backend.app.database.connection import connect
from backend.app.database.migrate import apply_migrations
from backend.tests_db.test_database import URL


def fixture(*names):
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for name in names:
        writer.writerow(dict(pl_name=name, hostname="Example star", pl_rade="1",
                             pl_insol="1", st_lum="0", pl_orbsmax="1",
                             pl_orbeccen="0", ra="180", dec="-40", disc_year="2020",
                             pl_radeerr1="0.1", pl_radeerr2="-0.2"))
    return output.getvalue().encode()


def source(raw, count):
    def fetch(query):
        if query == COUNT_QUERY:
            return f"total\n{count}\n".encode()
        if query == QUERY:
            return raw
        raise AssertionError(query)
    return fetch


class ValidationTests(unittest.TestCase):
    def test_canonical_sort_and_quality(self):
        a, details, quality = validate(fixture("B", "A"), 2, 2)
        b, _, _ = validate(fixture("A", "B"), 2, 2)
        self.assertEqual(a, b)
        self.assertEqual(details[0][0], "A")
        self.assertEqual(quality["unique_hosts"], 1)
        self.assertEqual(quality["missing"]["pl_eqt"], 2)
        self.assertEqual(quality["screenable"], 2)

    def test_reject_bad_response(self):
        for raw, count, prior in (
            (fixture("A"), 2, 1),
            (fixture("A"), 1, 10),
            (fixture("A", "A"), 2, 2),
            (fixture("A").replace(b"Example star", b""), 1, 1),
            (fixture("A").replace(b",180,", b",999,"), 1, 1),
            (fixture("A").replace(b",0.1,-0.2,", b",-0.1,-0.2,"), 1, 1),
            (b"<html>error</html>", 1, 1),
            (fixture("A").replace(b"hostname", b"pl_name", 1), 1, 1),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                validate(raw, count, prior)

    def test_count_query(self):
        self.assertEqual(fetch_catalog(1, fetch=source(fixture("A"), 1))[2]["rows"], 1)
        with self.assertRaises(ValueError):
            fetch_catalog(1, fetch=lambda _: b"error\nno\n")

    def test_retry_transient_only_and_bounded(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock()
        response.read.return_value = b"total\n2\n"
        opener = Mock(side_effect=[URLError("timeout"), response])
        sleep = Mock()
        self.assertEqual(request_csv(COUNT_QUERY, opener=opener, sleep=sleep), b"total\n2\n")
        self.assertEqual(opener.call_count, 2)
        sleep.assert_called_once_with(1)
        opener = Mock(side_effect=URLError("offline"))
        with self.assertRaises(URLError):
            request_csv(QUERY, opener=opener, sleep=Mock())
        self.assertEqual(opener.call_count, 3)
        opener = Mock(side_effect=HTTPError("url", 400, "bad query", {}, None))
        with self.assertRaises(HTTPError):
            request_csv(QUERY, opener=opener, sleep=Mock())
        self.assertEqual(opener.call_count, 1)

    def test_response_size(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock()
        response.read.return_value = b"x" * (16 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "size limit"):
            request_csv(QUERY, opener=Mock(return_value=response))


@unittest.skipUnless(URL, "Set ATLAS_TEST_DATABASE_URL to disposable PostgreSQL")
class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect(URL)
        self.schema = "atlas_ingest_" + uuid4().hex
        self.conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.addCleanup(self.cleanup_schema)
        self.conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(self.schema)))
        apply_migrations(self.conn)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.output = Path(self.directory.name)

    def cleanup_schema(self):
        try:
            self.conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.schema)))
        finally:
            self.conn.close()

    def test_idempotent_and_outage_preserves_last_snapshot(self):
        raw = fixture("A", "B")
        first = refresh(self.conn, self.output, 2, fetch=source(raw, 2))
        second = refresh(self.conn, self.output, 2, fetch=source(raw, 2))
        self.assertEqual(first["snapshot_id"], second["snapshot_id"])
        path = self.output / "snapshot.json.gz"
        original = path.read_bytes()
        for fetch in (Mock(side_effect=URLError("offline")), source(raw, 3)):
            with self.assertRaises((URLError, ValueError)):
                refresh(self.conn, self.output, 2, fetch=fetch)
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM planetary_details").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM catalog_snapshots").fetchone()[0], 1)
        self.assertEqual(dict(self.conn.execute("SELECT status,count(*) FROM ingestion_runs GROUP BY status").fetchall()),
                         {"success": 2, "failed": 2})
        self.assertEqual([r["status"] for r in json.loads((self.output / "runs.json").read_text())],
                         ["success", "success", "failed", "failed"])
        self.assertEqual(load_published(path)[0], second)

    def test_failed_database_write_rolls_back_and_preserves_publication(self):
        refresh(self.conn, self.output, 1, fetch=source(fixture("A"), 1))
        path = self.output / "snapshot.json.gz"
        original = path.read_bytes()
        self.conn.execute("ALTER TABLE planetary_details ADD CHECK (pl_name <> 'B')")
        with self.assertRaises(Exception):
            refresh(self.conn, self.output, 1, fetch=source(fixture("B"), 1))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM catalog_snapshots").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM planets WHERE pl_name='B'").fetchone()[0], 0)

    def test_tampered_snapshot_rejected(self):
        envelope = refresh(self.conn, self.output, 1, fetch=source(fixture("A"), 1))
        path = self.output / "snapshot.json.gz"
        envelope["catalog_csv"] += "tampered"
        write_json(path, envelope, compress=True)
        with self.assertRaisesRegex(ValueError, "checksum"):
            load_published(path)


if __name__ == "__main__":
    unittest.main()
