"""Integration tests against an actual disposable PostgreSQL schema.

Set ATLAS_TEST_DATABASE_URL explicitly. Tests never drop pre-existing schemas.
"""

import os
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

import pandas as pd
import psycopg
from psycopg import sql

from backend.app.catalog import DATA_DIR, analyze_catalog
from backend.app.database.connection import connect
from backend.app.database.migrate import apply_migrations
from backend.app.database.queries import (
    catalog_counts, latest_snapshot, list_planets, planet_profile,
    ranked_candidates, read_catalog,
)
from backend.app.database.seed import import_snapshot, parse_snapshot

HEADER = "pl_name,pl_rade,pl_insol,pl_orbsmax,st_lum,st_teff,pl_eqt"
VALID = "Example b,1,1,1,0,5800,255"
URL = os.environ.get("ATLAS_TEST_DATABASE_URL")


class ParseTests(unittest.TestCase):
    def test_reject_duplicate_name(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_snapshot(f"{HEADER}\n{VALID}\n{VALID}\n".encode())

    def test_reject_nonfinite_or_impossible_measurement(self):
        for row in ("A,NaN,1,1,0,5800,255", "A,1,1,0,0,5800,255",
                    "A,1,-1,1,0,5800,255"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_snapshot(f"{HEADER}\n{row}\n".encode())

    def test_preserve_missing_and_zero_flux(self):
        rows = parse_snapshot(f"{HEADER}\nA,,0,1,-1,,\n".encode())
        self.assertEqual(rows, [("A", None, None, 0.0, 1.0, -1.0, None, None)])

    def test_reject_missing_columns_or_empty_input(self):
        for raw in (b"pl_name\nA\n", f"{HEADER}\n".encode()):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_snapshot(raw)


@unittest.skipUnless(URL, "Set ATLAS_TEST_DATABASE_URL to a disposable PostgreSQL database")
class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = connect(URL)
        cls.schema = "atlas_test_" + uuid4().hex
        cls.conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(cls.schema)))
        cls.addClassCleanup(cls.cleanup_schema)
        cls.conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(cls.schema)))
        cls.applied = apply_migrations(cls.conn)
        cls.snapshot = import_snapshot(cls.conn, DATA_DIR / "exoplanets.csv")

    @classmethod
    def cleanup_schema(cls):
        try:
            cls.conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(cls.schema)))
        finally:
            cls.conn.close()

    def test_migrations_are_repeatable(self):
        self.assertEqual(self.applied, ["001_catalog.sql", "002_ingestion.sql"])
        self.assertEqual(apply_migrations(self.conn), [])
        self.assertEqual(self.conn.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 2)

    def test_migration_checksum_rejects_edited_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "001_catalog.sql"
            path.write_text("-- altered", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "modified"):
                apply_migrations(self.conn, Path(directory))

    def test_catalog_counts_and_full_ranking_match_v1(self):
        self.assertEqual(catalog_counts(self.conn, self.snapshot),
                         {"total": 6451, "valid": 5816, "rocky": 1440, "candidates": 39})
        actual = pd.DataFrame(ranked_candidates(self.conn, self.snapshot))
        expected = pd.read_csv(DATA_DIR / "ranked_exoplanets.csv")
        # Name is a deterministic tie-break in SQL; compare scores by name.
        pd.testing.assert_series_equal(
            actual.set_index("pl_name")["earth_similarity_score"].sort_index(),
            expected.set_index("pl_name")["earth_similarity_score"].sort_index(),
            check_exact=False, rtol=1e-12, atol=1e-12,
        )
        self.assertEqual(actual.iloc[0]["pl_name"], "Teegarden's Star b")

    def test_full_database_catalog_feeds_existing_analytics(self):
        result = analyze_catalog(read_catalog(self.conn, self.snapshot))
        self.assertEqual(len(result.raw), 6451)
        self.assertEqual(len(result.ranked), 39)
        self.assertEqual(result.insolation.count, 5552)
        self.assertAlmostEqual(result.insolation.median_discrepancy, 3.9598993408477936)

    def test_identical_import_is_idempotent(self):
        before = self.conn.execute(
            "SELECT imported_at FROM catalog_snapshots WHERE snapshot_id = %s", (self.snapshot,)
        ).fetchone()
        self.assertEqual(import_snapshot(self.conn, DATA_DIR / "exoplanets.csv"), self.snapshot)
        self.assertEqual(catalog_counts(self.conn, self.snapshot)["total"], 6451)
        after = self.conn.execute(
            "SELECT imported_at FROM catalog_snapshots WHERE snapshot_id = %s", (self.snapshot,)
        ).fetchone()
        self.assertEqual(before, after)

    def test_query_filters_pagination_and_literal_search(self):
        first = list_planets(self.conn, self.snapshot, limit=5)
        second = list_planets(self.conn, self.snapshot, limit=5, offset=5)
        self.assertFalse({row["pl_name"] for row in first} & {row["pl_name"] for row in second})
        candidates = list_planets(self.conn, self.snapshot, search="trappist", candidates_only=True,
                                  max_radius=1.8, min_flux=0.35, max_flux=1.5)
        self.assertTrue(candidates)
        self.assertTrue(all("trappist" in row["pl_name"].lower() for row in candidates))
        self.assertEqual(list_planets(self.conn, self.snapshot, search="%' OR 1=1 --"), [])
        for options in ({"sort": "pl_name;DROP TABLE planets"}, {"limit": 501}, {"offset": -1},
                        {"min_flux": float("inf")}, {"min_flux": 2, "max_flux": 1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                list_planets(self.conn, self.snapshot, **options)

    def test_profile_and_unknown_host(self):
        profile = planet_profile(self.conn, self.snapshot, "Teegarden's Star b")
        self.assertEqual(profile["pl_name"], "Teegarden's Star b")
        self.assertIsNone(profile["host_name"])
        self.assertIsNone(planet_profile(self.conn, self.snapshot, "not a planet"))

    def test_constraints_reject_invalid_values_and_unknown_host(self):
        base = "UPDATE planetary_measurements SET {} WHERE snapshot_id = %s AND pl_name = %s"
        for expression, error in [
            ("pl_rade = -1", psycopg.errors.CheckViolation),
            ("pl_rade = 'NaN'::float8", psycopg.errors.CheckViolation),
            ("host_name = 'invented host'", psycopg.errors.ForeignKeyViolation),
        ]:
            with self.subTest(expression=expression), self.assertRaises(error):
                with self.conn.transaction():
                    self.conn.execute(base.format(expression), (self.snapshot, "Teegarden's Star b"))
        self.assertEqual(catalog_counts(self.conn, self.snapshot)["total"], 6451)

    def test_atomic_import_rolls_back_on_database_failure(self):
        # Trigger an error on a second row after snapshot/identity inserts.
        self.conn.execute("""
            CREATE FUNCTION reject_test_planet() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NEW.pl_name = 'Reject me' THEN RAISE EXCEPTION 'test rejection'; END IF;
                RETURN NEW;
            END
            $$
        """)
        self.conn.execute("""
            CREATE TRIGGER reject_test_planet BEFORE INSERT ON planetary_measurements
            FOR EACH ROW EXECUTE FUNCTION reject_test_planet()
        """)
        try:
            before = self.conn.execute("SELECT count(*) FROM catalog_snapshots").fetchone()[0]
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "failure.csv"
                path.write_text(f"{HEADER}\n{VALID}\nReject me,1,1,1,0,5800,255\n")
                with self.assertRaises(psycopg.errors.RaiseException):
                    import_snapshot(self.conn, path)
            self.assertEqual(self.conn.execute("SELECT count(*) FROM catalog_snapshots").fetchone()[0], before)
            self.assertIsNone(self.conn.execute(
                "SELECT pl_name FROM planets WHERE pl_name = 'Reject me'"
            ).fetchone())
        finally:
            self.conn.execute("DROP TRIGGER reject_test_planet ON planetary_measurements")
            self.conn.execute("DROP FUNCTION reject_test_planet()")

    def test_new_snapshot_keeps_previous_data_and_explicit_host(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new.csv"
            path.write_text(f"{HEADER},hostname\n{VALID},Example\n")
            other = import_snapshot(self.conn, path)
        self.assertNotEqual(other, self.snapshot)
        self.assertEqual(catalog_counts(self.conn, other)["total"], 1)
        self.assertEqual(catalog_counts(self.conn, self.snapshot)["total"], 6451)
        self.assertEqual(planet_profile(self.conn, other, "Example b")["host_name"], "Example")
        # Latest is the last successfully imported snapshot.
        self.assertEqual(latest_snapshot(self.conn)["snapshot_id"], other)


if __name__ == "__main__":
    unittest.main()
