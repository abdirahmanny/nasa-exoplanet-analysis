"""Reproducible CPU-only clustering; no training in the public read API."""
import argparse
import gzip
import json
from pathlib import Path
import os
import tempfile
import time

import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from ..analytics.report import read_publication
from ..catalog import DATA_DIR

VERSION = "atlas-clusters-v1"
FEATURES = ("pl_rade", "pl_insol", "pl_orbper", "st_teff")
SEED = 42
MAX_SAMPLE = 1000
STABILITY_RUNS = 5


def feature_frame(planets):
    if not {"pl_name", *FEATURES}.issubset(planets.columns):
        raise ValueError("Missing clustering features")
    frame = planets.sort_values("pl_name").reset_index(drop=True)
    if frame.pl_name.isna().any() or frame.pl_name.duplicated().any():
        raise ValueError("Planet identifiers must be unique")
    values = frame[list(FEATURES)].to_numpy(dtype=float)
    valid = np.isfinite(values) & (values > 0)
    for i, flag in enumerate(("pl_radelim", "pl_insollim")):
        if flag in frame:
            valid[:, i] &= frame[flag].isna() | frame[flag].eq(0)
    keep = valid.all(axis=1)
    missing = dict(zip(FEATURES, (~valid).sum(axis=0).astype(int).tolist()))
    return frame.loc[keep].reset_index(drop=True), values[keep], missing


def make_model(spec, seed=SEED):
    if spec["algorithm"] == "kmeans":
        return KMeans(n_clusters=spec["k"], n_init=10, random_state=seed, max_iter=300)
    return DBSCAN(eps=spec["eps"], min_samples=12, n_jobs=1)


def stable_labels(labels, sizes):
    # Canonical identifiers by median physical radius. Noise remains -1.
    ids = sorted(set(labels) - {-1}, key=lambda k: (float(np.median(sizes[labels == k])), int(k)))
    mapping = {old: new for new, old in enumerate(ids)}
    return np.array([mapping.get(label, -1) for label in labels], dtype=int)


def evaluate(x, labels, spec):
    keep = labels != -1
    groups, counts = np.unique(labels[keep], return_counts=True)
    coverage = float(keep.mean())
    sil = None
    if 2 <= len(groups) < int(keep.sum()):
        # Keep fixed seed and sample cap; exclude noise and disclose coverage.
        try:
            sil = float(silhouette_score(x[keep], labels[keep],
                                         sample_size=min(MAX_SAMPLE, int(keep.sum())), random_state=SEED))
        except ValueError:
            pass
    return {**spec, "clusters": len(groups), "assigned_fraction": coverage,
            "noise_count": int((~keep).sum()), "smallest_cluster": int(counts.min()) if len(counts) else 0,
            "silhouette": sil}


def stability(x, labels, spec):
    rng = np.random.default_rng(SEED)
    scores = []
    for i in range(STABILITY_RUNS):
        inds = np.sort(rng.choice(len(x), size=max(2, int(.8 * len(x))), replace=False))
        if len(inds) < spec.get("k", 2):
            continue
        # Compare labels on common points. ARI is invariant to label permutations;
        # DBSCAN noise is treated as one label in this stability diagnostic.
        alternative = make_model(spec, SEED + i + 1).fit_predict(x[inds])
        scores.append(float(adjusted_rand_score(labels[inds], alternative)))
    return {"runs": len(scores), "subsample_fraction": .8,
            "mean_ari": float(np.mean(scores)) if scores else None,
            "min_ari": float(np.min(scores)) if scores else None, "ari": scores}


def train(planets, snapshot_id):
    started = time.perf_counter()
    eligible, values, missing = feature_frame(planets)
    if len(eligible) < 30:
        raise ValueError("At least 30 complete records required for model comparison")
    with threadpool_limits(limits=1):
        logged = np.log10(values)
        scaler = StandardScaler()
        x = scaler.fit_transform(logged)
        if np.any(scaler.var_ == 0):
            raise ValueError("Clustering requires nonconstant features")
        pca = PCA(n_components=2, svd_solver="full")
        coords = pca.fit_transform(x)
        specs = [{"algorithm": "kmeans", "k": k} for k in range(2, 7)]
        specs += [{"algorithm": "dbscan", "eps": eps} for eps in (.15, .25, .35, .45, .65, .85, 1.05)]
        trials, labels_by_trial = [], []
        for spec in specs:
            labels = make_model(spec).fit_predict(x)
            trials.append(evaluate(x, labels, spec))
            labels_by_trial.append(labels)
        selected = {}
        for algorithm in ("kmeans", "dbscan"):
            acceptable = [i for i, trial in enumerate(trials)
                          if trial["algorithm"] == algorithm and trial["silhouette"] is not None
                          and trial["assigned_fraction"] >= .8
                          and trial["smallest_cluster"] >= max(2, int(.01 * len(x)))]
            if not acceptable:
                continue
            idx = max(acceptable, key=lambda i: trials[i]["silhouette"])
            spec, labels = specs[idx], labels_by_trial[idx]
            labels = stable_labels(labels, values[:, 0])
            profiles = []
            for label in sorted(set(labels)):
                mask = labels == label
                profiles.append({"cluster": int(label), "count": int(mask.sum()),
                                 "median": dict(zip(FEATURES, np.median(values[mask], axis=0).tolist()))})
            selected[algorithm] = {"trial": trials[idx], "stability": stability(x, labels, spec),
                                   "profiles": profiles, "labels": labels.tolist()}
    points = [{"pl_name": name, "pc1": round(float(pos[0]), 7), "pc2": round(float(pos[1]), 7)}
              for name, pos in zip(eligible.pl_name, coords)]
    return {"model_version": VERSION, "snapshot_id": snapshot_id, "sklearn_version": sklearn.__version__,
            "seed": SEED, "features": list(FEATURES), "transform": "log10_then_standard_scale",
            "catalog_rows": len(planets), "eligible_rows": len(eligible), "excluded_rows": len(planets)-len(eligible),
            "unusable_by_feature": missing, "scaler": {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()},
            "pca": {"explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
                    "components": pca.components_.tolist(), "mean": pca.mean_.tolist()},
            "selection_rule": "highest sampled silhouette within algorithm; >=80% assigned and >=1% smallest cluster",
            "silhouette_sample_cap": MAX_SAMPLE, "trials": trials, "models": selected, "points": points,
            "training_seconds": round(time.perf_counter()-started, 3)}


def publish(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(report, separators=(",", ":"), allow_nan=False).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(gzip.compress(raw, mtime=0))
            tmp.close()
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", type=Path, default=DATA_DIR/"published/snapshot.json.gz")
    p.add_argument("--output", type=Path, default=DATA_DIR/"published/clusters.json.gz")
    a = p.parse_args()
    envelope, planets = read_publication(a.snapshot)
    report = train(planets, envelope["snapshot_id"])
    publish(a.output, report)
    print(json.dumps({k: v for k, v in report.items() if k not in ("points", "models")}, indent=2))
    for k, v in report["models"].items():
        print(k, v["trial"], v["stability"])


if __name__ == "__main__":
    main()
