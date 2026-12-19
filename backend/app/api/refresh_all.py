"""Refresh and republish all derived data as a coherent bundle."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from ..catalog import DATA_DIR
from ..database.connection import connect
from ..database.migrate import apply_migrations
from ..database.seed import parse_snapshot
from ..ingestion import refresh, write_json
from ..analytics.report import read_publication
from ..ml.train import train, publish
from .export import export


def derive(directory):
    # Derive in a temporary directory; final bundle includes everything in one file.
    with TemporaryDirectory(dir=directory) as temp:
        stage=Path(temp)
        for name in ("snapshot.json.gz","runs.json"):
            shutil.copy2(directory/name,stage/name)
        envelope,frame=read_publication(stage/"snapshot.json.gz")
        publish(stage/"clusters.json.gz",train(frame,envelope["snapshot_id"]))
        publish(stage/"bundle.json.gz",export(stage))
        for name in ("clusters.json.gz","bundle.json.gz"):
            (stage/name).replace(directory/name)


def run(directory=DATA_DIR/"published"):
    directory.mkdir(parents=True,exist_ok=True)
    names=("snapshot.json.gz","clusters.json.gz","bundle.json.gz")
    with TemporaryDirectory(dir=directory) as temp:
        backup=Path(temp)
        for name in names:
            if (directory/name).exists(): shutil.copy2(directory/name,backup/name)
        try:
            baseline=len(parse_snapshot((DATA_DIR/"exoplanets.csv").read_bytes()))
            with connect() as conn:
                apply_migrations(conn)
                refresh(conn,directory,baseline)
            derive(directory)
        except Exception:
            for name in names:
                if (backup/name).exists(): (backup/name).replace(directory/name)
                else: (directory/name).unlink(missing_ok=True)
            history=directory/"runs.json"
            if history.exists():
                runs=json.loads(history.read_text(encoding="utf-8"))
                if runs and runs[-1]["status"]=="success":
                    runs[-1]["pipeline_status"]="derived_publication_failed"
                    write_json(history,runs)
                # Preserve prior catalog & model but carry updated failed-run history if possible.
                if all((directory/name).exists() for name in names[:2]):
                    try: publish(directory/"bundle.json.gz",export(directory))
                    except Exception: pass
            raise

if __name__=="__main__": run()
