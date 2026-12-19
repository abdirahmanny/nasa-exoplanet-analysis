"""Derived publication failure recovery, without external network calls."""
import gzip,json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
from backend.app.api.refresh_all import run
from backend.app.catalog import DATA_DIR
from backend.app.ingestion import write_json

class RefreshAllTests(unittest.TestCase):
    def test_derived_failure_restores_previous_source_and_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            for name in ("snapshot.json.gz","clusters.json.gz","bundle.json.gz","runs.json"):
                shutil.copy2(DATA_DIR/"published"/name,directory/name)
            before=(directory/"snapshot.json.gz").read_bytes()
            old_model=(directory/"clusters.json.gz").read_bytes()
            def fake_refresh(conn,path,baseline):
                (path/"snapshot.json.gz").write_bytes(b"invalid new catalog")
                write_json(path/"runs.json",[{"run_id":"new-test-run","status":"success","started_at":"test","finished_at":"test"}])
            with patch("backend.app.api.refresh_all.connect",return_value=MagicMock()),patch("backend.app.api.refresh_all.apply_migrations"),patch("backend.app.api.refresh_all.refresh",side_effect=fake_refresh),patch("backend.app.api.refresh_all.derive",side_effect=ValueError("test")):
                with self.assertRaises(ValueError):run(directory)
            self.assertEqual((directory/"snapshot.json.gz").read_bytes(),before)
            self.assertEqual((directory/"clusters.json.gz").read_bytes(),old_model)
            with gzip.open(directory/"bundle.json.gz","rt") as f: published=json.load(f)
            self.assertEqual(published["runs"][-1]["pipeline_status"],"derived_publication_failed")
            self.assertEqual(published["snapshot_id"],published["clusters"]["snapshot_id"])

    def test_connection_failure_records_new_run_and_restores_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            for name in ("snapshot.json.gz","clusters.json.gz","bundle.json.gz","runs.json"):
                shutil.copy2(DATA_DIR/"published"/name,directory/name)
            before=json.loads((directory/"runs.json").read_text())
            with patch("backend.app.api.refresh_all.connect",side_effect=RuntimeError("unavailable")):
                with self.assertRaises(RuntimeError):run(directory)
            after=json.loads((directory/"runs.json").read_text())
            self.assertNotEqual(after[-1]["run_id"],before[-1]["run_id"])
            self.assertEqual(after[-1]["status"],"failed")
            self.assertEqual(after[-1]["pipeline_status"],"refresh_failed")

if __name__=="__main__":unittest.main()
