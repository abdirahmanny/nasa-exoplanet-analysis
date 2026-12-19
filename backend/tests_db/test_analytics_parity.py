"""Prove SQL and full-data fallback yield identical V2 rankings."""
import unittest
from uuid import uuid4

import pandas as pd
from psycopg import sql

from backend.app.analytics.engine import prepare_catalog, score_catalog
from backend.app.analytics.report import read_publication
from backend.app.catalog import DATA_DIR
from backend.app.database.connection import connect
from backend.app.database.migrate import apply_migrations
from backend.app.database.queries import read_analytics_catalog
from backend.app.ingestion import load_published, store_catalog
from backend.tests_db.test_database import URL


@unittest.skipUnless(URL, "Set ATLAS_TEST_DATABASE_URL to disposable PostgreSQL")
class AnalyticsParityTests(unittest.TestCase):
    def test_full_catalog_sql_and_snapshot_parity(self):
        path = DATA_DIR / "published/snapshot.json.gz"
        envelope, raw, details = load_published(path)
        _, csv = read_publication(path)
        with connect(URL) as conn:
            schema = "atlas_analytics_" + uuid4().hex
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            try:
                conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
                apply_migrations(conn)
                with conn.transaction():
                    snapshot_id = store_catalog(conn, raw, details)
                self.assertEqual(snapshot_id, envelope["snapshot_id"])
                database = read_analytics_catalog(conn, snapshot_id)
                columns = ["pl_name", "score", "coverage", "candidate", "candidate_rank",
                           "partial_interval_min", "partial_interval_max", "error_weight_coverage"]
                a = score_catalog(prepare_catalog(csv))[columns].set_index("pl_name").sort_index()
                b = score_catalog(prepare_catalog(database))[columns].set_index("pl_name").sort_index()
                pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-12, atol=1e-12)
            finally:
                conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


if __name__ == "__main__":
    unittest.main()
