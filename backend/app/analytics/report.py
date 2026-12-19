"""Offline analytics CLI, using the complete checked-in NASA publication."""

import argparse
import gzip
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

import pandas as pd

from ..catalog import DATA_DIR
from .engine import (FEATURES, MODEL_VERSION, REFERENCE, compare_v1, normalize_weights,
                     prepare_catalog, score_catalog, sensitivity)

MAX_JSON_BYTES = 32 * 1024 * 1024


def read_publication(path):
    """Verify publication identity before computing; no DB/API/network required."""
    with gzip.open(path, "rb") as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("Publication too large")
    envelope = json.loads(raw)
    if envelope.get("schema_version") != 1:
        raise ValueError("Unsupported publication schema")
    csv = envelope["catalog_csv"]
    if sha256(csv.encode("utf-8")).hexdigest() != envelope["snapshot_id"]:
        raise ValueError("Publication checksum mismatch")
    # Only blank fields represent missing source measurements; names stay literal.
    frame = pd.read_csv(StringIO(csv), keep_default_na=False, na_values=[""])
    if len(frame) != envelope["quality"]["rows"]:
        raise ValueError("Publication row count mismatch")
    return envelope, frame


def records(frame):
    return json.loads(frame.to_json(orient="records", double_precision=12))


def build_report(envelope, planets, weights=None, *, scenarios=128, seed=42,
                 include_catalog=False):
    prepared = prepare_catalog(planets)
    scored = score_catalog(prepared, weights)
    comparison, agreement = compare_v1(scored)
    stability = sensitivity(prepared, weights, scenarios=scenarios, seed=seed)
    candidates = scored[scored.candidate_rank.notna()].merge(stability, on="pl_name", how="left")
    report = {
        "model_version": MODEL_VERSION,
        "snapshot_id": envelope["snapshot_id"],
        "fetched_at": envelope["fetched_at"],
        "reference": dict(zip(FEATURES, REFERENCE.tolist())),
        "weights": dict(zip(FEATURES, normalize_weights(weights).tolist())),
        "summary": {
            "catalog_rows": len(scored),
            "screenable": int(scored.screenable.sum()),
            "candidates": int(scored.candidate.sum()),
            "ranked_candidates": len(candidates),
            "full_weight_coverage": int((scored.coverage >= 1 - 1e-12).sum()),
            "radius_flux_error_pairs": int((scored.radius_error_available & scored.insolation_error_available).sum()),
            "comparison": agreement,
        },
        "sensitivity": {"scenarios": scenarios, "seed": seed, "relative_weight_variation": 0.5, "top_k": 10},
        "candidates": records(candidates),
        "v1_comparison": records(comparison),
    }
    if include_catalog:
        report["catalog"] = records(scored)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=DATA_DIR / "published/snapshot.json.gz")
    parser.add_argument("--weights", type=float, nargs=4, metavar=("RADIUS", "FLUX", "MASS", "TEMP"))
    parser.add_argument("--scenarios", type=int, default=128)
    parser.add_argument("--include-catalog", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    envelope, planets = read_publication(args.snapshot)
    weights = dict(zip(FEATURES, args.weights)) if args.weights is not None else None
    report = build_report(envelope, planets, weights, scenarios=args.scenarios,
                          include_catalog=args.include_catalog)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, allow_nan=False))
    print("Top candidates:", ", ".join(x["pl_name"] for x in report["candidates"][:5]))


if __name__ == "__main__":
    main()
