# Unsupervised learning

Run `python -m pip install -r backend/requirements-ml.txt` then `python -m backend.app.ml.train`. The CPU batch creates a gzip JSON artifact tied to the catalog SHA-256; no Python pickle or training at request time. The full original catalog remains available, even records excluded from clustering.

Features: positive point radius, insolation, period and stellar effective temperature. Missing, zero, invalid and explicitly limited inputs are excluded, never imputed. Log10 reduces scale/skew; StandardScaler balances the log features. K-means (k=2–6, 10 initializations) and DBSCAN (eps=.15,.25,.35,.45,.65,.85,1.05; min_samples=12) are evaluated by a reproducible silhouette sample of up to 1,000 assigned points, assignment fraction and smallest cluster. Selection requires >=80% assigned, >=1% smallest cluster and a defined silhouette; highest silhouette within each algorithm. Noise is excluded from silhouette. PCA fits the same transformed input; its two components are visualization coordinates, not sky positions. Cluster IDs are ordered by median radius. Profiles report medians in original units. Five seeded 80% subsample refits measure adjusted Rand agreement with full-data labels on shared points (noise is a label); this is descriptive stability, not ground truth validation.

## Snapshot results (December 18, 2026)
- 5,775 of 6,488 planets eligible (713 excluded); 12 configurations evaluated.
- Selected K-means k=2, sampled silhouette 0.4179, 100% assigned, smallest group 1,105. Mean subsample ARI 0.9927, minimum 0.9818.
- PCA components explain 50.64% and 31.82% of transformed variance (82.46% total).
- DBSCAN did not meet acceptance: eps=.35 assigned 88.78% with four groups, smallest six and silhouette 0.1455; higher eps yielded one group. All trials (including undefined silhouette) preserved. No DBSCAN model is promoted.
- Actual training under one numerical thread took roughly one second on the test CPU. Runtime varies with hardware and workload.
- 30 offline tests passed, including deterministic training, artifact identity, eligibility and noise handling. Earlier database tests are unchanged.

Unsupervised grouping does not determine habitability. Correlation among features, selection effects, survey biases, missingness and the specific transformation/parameter grid affect clusters. Similarity ranking is a separate deterministic model.
