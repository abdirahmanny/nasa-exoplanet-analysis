"""Generate one portable, coherent, complete read bundle from batch artifacts."""
import argparse
import json
from pathlib import Path
import numpy as np

from ..analytics.engine import FEATURES, prepare_catalog, score_catalog, compare_v1
from ..analytics.report import read_publication, records
from ..catalog import DATA_DIR
from ..ml.publication import load_clusters
from ..ml.train import publish


def export(directory):
    envelope, raw = read_publication(directory/"snapshot.json.gz")
    clusters = load_clusters(directory/"clusters.json.gz", envelope["snapshot_id"])
    prepared = prepare_catalog(raw)
    scored = score_catalog(prepared)
    comparison, agreement = compare_v1(scored)
    # All rows in canonical name order. Nulls, original provenance and coordinates retained.
    catalog = {"columns": list(raw.columns), "rows": json.loads(raw.sort_values("pl_name").to_json(
        orient="values", double_precision=15))}
    features = []
    for i, row in prepared.frame.iterrows():
        features.append({"name": row.pl_name, "candidate": bool(row.candidate),
                         "screenable": bool(row.screenable),
                         "s": [float(v) if np.isfinite(v) else None for v in prepared.similarities[i]],
                         "lo": prepared.minimum[i].tolist(), "hi": prepared.maximum[i].tolist(),
                         "errors": prepared.error_available[i].tolist()})
    return {"schema_version": 1, "snapshot_id": envelope["snapshot_id"],
            "fetched_at": envelope["fetched_at"], "source": envelope["source"],
            "quality": envelope["quality"], "query": envelope["query"],
            "catalog": catalog, "features": features,
            "ranking": {"model_version":"atlas-similarity-v2.0","feature_names":list(FEATURES),
                        "defaults":[.30,.40,.15,.15], "v1_comparison":records(comparison),
                        "agreement":agreement, "scenario_seed":42,
                        "scenario_factors":np.random.default_rng(42).uniform(.5,1.5,size=(128,4)).tolist()},
            "clusters": clusters,
            "runs": json.loads((directory/"runs.json").read_text(encoding="utf-8"))}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",type=Path,default=DATA_DIR/"published")
    args=parser.parse_args()
    bundle=export(args.directory)
    path=args.directory/"bundle.json.gz"
    publish(path,bundle)
    print(f"Published {len(bundle['catalog']['rows'])} rows, {path.stat().st_size:,} compressed bytes, snapshot {bundle['snapshot_id']}")

if __name__=="__main__":
    main()
