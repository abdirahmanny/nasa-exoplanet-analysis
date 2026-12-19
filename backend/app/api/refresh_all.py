"""Refresh and republish all derived data as a coherent bundle."""
import json
from datetime import datetime,timezone
from uuid import uuid4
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
    history=directory/"runs.json"
    started=datetime.now(timezone.utc).isoformat()
    previous_runs=json.loads(history.read_text(encoding="utf-8")) if history.exists() else []
    previous_id=previous_runs[-1]["run_id"] if previous_runs else None
    with TemporaryDirectory(dir=directory) as temp:
        backup=Path(temp)
        for name in names:
            if (directory/name).exists(): shutil.copy2(directory/name,backup/name)
        refreshed=False
        try:
            baseline=len(parse_snapshot((DATA_DIR/"exoplanets.csv").read_bytes()))
            with connect() as conn:
                apply_migrations(conn)
                refresh(conn,directory,baseline)
            refreshed=True
            derive(directory)
        except Exception as exc:
            for name in names:
                if (backup/name).exists(): (backup/name).replace(directory/name)
                else: (directory/name).unlink(missing_ok=True)
            runs=json.loads(history.read_text(encoding="utf-8")) if history.exists() else []
            if refreshed and runs and runs[-1]["run_id"]!=previous_id:
                runs[-1]["pipeline_status"]="derived_publication_failed"
                runs[-1]["error"]=type(exc).__name__
            elif not runs or runs[-1]["run_id"]==previous_id:
                runs.append({"run_id":str(uuid4()),"started_at":started,
                             "finished_at":datetime.now(timezone.utc).isoformat(),
                             "status":"failed","pipeline_status":"refresh_failed","error":type(exc).__name__})
            write_json(history,runs[-30:])
            # Preserve prior catalog & model but carry updated failed-run history if possible.
            if all((directory/name).exists() for name in names[:2]):
                try: publish(directory/"bundle.json.gz",export(directory))
                except Exception: pass
            raise

if __name__=="__main__": run()
