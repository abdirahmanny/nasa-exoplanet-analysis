"""Lightweight model-artifact reader; intentionally does not import sklearn."""
import gzip
import json


def load_clusters(path, snapshot_id):
    with gzip.open(path, "rb") as stream:
        raw = stream.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError("Cluster artifact too large")
    artifact = json.loads(raw)
    if artifact.get("model_version") != "atlas-clusters-v1" or artifact.get("snapshot_id") != snapshot_id:
        raise ValueError("Cluster artifact version or snapshot mismatch")
    points = artifact["points"]
    if len(points) != artifact["eligible_rows"] or len({p["pl_name"] for p in points}) != len(points):
        raise ValueError("Invalid cluster point count")
    if any(len(m["labels"]) != len(points) for m in artifact["models"].values()):
        raise ValueError("Invalid model label count")
    return artifact
