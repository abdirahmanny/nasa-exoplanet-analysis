# Architecture

## Stage 1 (implemented)

The legacy Streamlit dashboard is kept functional while its analytical responsibilities move into framework-independent Python functions.

```text
data/exoplanets.csv
          |
    load_catalog
          |
    analyze_catalog
     /           \
screen + rank     compare insolation
     |                    |
     +---- CatalogAnalysis +
              |
          /        \
    analysis.py     app.py
    CSV + plots     Streamlit + Plotly
```

- `backend/app/catalog.py`: snapshot loading, required-column check and pipeline orchestration.
- `backend/app/preprocessing/screening.py`: missing-value handling and the original inclusive screening thresholds.
- `backend/app/analytics/similarity.py`: Earth-distance ranking.
- `backend/app/analytics/insolation.py`: vectorized consistency check and summary metrics.
- `backend/tests/test_catalog.py`: offline fixture and snapshot regression tests.
- `assets/style.css`: existing Streamlit styling, moved out of the Python source.
- `analysis.py`: CLI to generate ranked CSV and static figures. No work occurs on import.
- `app.py`: legacy presentation layer, caching computed results by snapshot modification time.

Paths are relative to the repository, not the caller's working directory. The original CSV and ranking fixture stay unchanged. The original comparison cohort requires a recorded radius as well as the inputs for flux; this is intentional for V1 regression parity. Stage 4 can explicitly revise that cohort and record differences.

## Stage 2 (implemented)

PostgreSQL stores stable planet identities, optional explicit host identities, immutable content-addressed catalog snapshots, and per-snapshot measurements. Numbered SQL migrations use a checksum ledger and transactional locking. The local seeder validates and imports the original CSV in one transaction, deduplicating identical inputs by SHA-256. A SQL query layer supports profile lookup, bounded pagination, search, physical filters, candidate ranking and aggregation. The full stored catalog can also feed the existing NumPy/Pandas pipeline. See [DATABASE.md](DATABASE.md).

The original Streamlit app is still the V1 presentation layer; the database is a working V2 backend component, not yet wired into the public application.

## Stage 3 (implemented)

Live NASA TAP retrieval validates the count, selected schema, field ranges, and historical catalog size before transactional import. An extended details table and ingestion run log retain typed values and quality metrics. The gzip JSON publication bundles the complete canonical CSV and its provenance; atomic file replacement preserves the last valid catalog on failed refreshes. A bounded public-runner workflow is prepared but inactive on the V2 branch. See [INGESTION.md](INGESTION.md).

## Stage 4 (implemented)

The vectorized analytical engine prepares per-feature similarities, coverage, and partial error bounds once, then applies normalized weights and reproducible sensitivity scenarios. Both PostgreSQL and the verified compressed publication feed the same engine. The offline CLI emits model/snapshot provenance, all candidate ranks, a V1 comparison, and optionally the entire catalog. See [ANALYTICS.md](ANALYTICS.md).

## V2 implemented architecture

```text
NASA TAP/PSCompPars
       |
       v
Python ingestion -> schema / range validation -> PostgreSQL transaction
       |                                           |
       +---------------- data quality report <-----+
                                                   |
                                      feature engineering / analytics
                                                   |
                                      CPU clustering / evaluation
                                                   |
                               versioned, validated snapshot + manifest
                                             /              \
                                   FastAPI read API      static data fallback
                                             \              /
                                              Next.js UI
```

### Responsibilities

- Ingestion: selected ADQL fields, timeouts, bounded retries, reproducible query metadata, source timestamp (when known), atomic refresh and failure handling.
- Database: migrations, planet and host-star keys, nullability/constraints, indexes, idempotent upserts, run records, snapshot identifiers. A composite upstream record does not imply every field shares the same reference.
- Analytics: configurable feature weights and normalized Earth distance. Keep the original V1 algorithm as a baseline. Handle missing values explicitly. Measure sensitivity and propagate uncertainty only for available uncertainty fields; clearly show unknowns.
- ML: CPU-only feature selection, transformations and scaling; compare K-Means with DBSCAN where justified. Use silhouette metrics, cluster profiles and repeated-seed/subsample stability; label PCA as visualization rather than evidence of habitability. Do not label unsupervised clusters habitable or uninhabitable.
- API: versioned read-only catalog, data quality and analytics endpoints with typed inputs, bounded pagination, sort allowlists, consistent snapshot identity, validation and cache headers.
- UI: Next.js/TypeScript with a cinematic homepage and scientific observatory. Plotly for precise measurements and interactive graphs; Three.js only where it adds meaningful exploration.
- Publication: a successful batch produces an immutable, full-data portable snapshot and manifest. Requests never trigger ingestion or model training. A failed refresh leaves the last validated snapshot intact.

### Data serving and $0 constraint

The analytical pipeline writes and queries real PostgreSQL. Local and CI development can use containerized PostgreSQL; a hosted Supabase Free project is optional and must have confirmed free capacity. Never require a paid database to access the public app. If hosted PostgreSQL is unavailable, the same pipeline can bootstrap its database from the last published inputs and publish a new snapshot after a successful batch. See [ZERO_COST.md](ZERO_COST.md).

The public UI must expose all successfully published catalog records, ranking controls, model comparison/evaluation outputs, pipeline history and visualizations. Snapshot-based delivery is a normal operating mode, not a reduced demo. A portable read-only data bundle and deterministic bounded calculations must support the same user-visible analytical features when the live API/database is unavailable. Stale data must be labeled with its timestamp and refresh status.

FastAPI and Next.js remain separate deployment units so batch libraries, models and Matplotlib do not unnecessarily inflate request-time serverless bundles. Confirm restrictive hosting limits with actual builds and benchmarks before committing to the public hosting configuration.

### Repository growth

```text
backend/app/
  catalog.py
  preprocessing/
  analytics/
  ingestion/      # Stage 3
  database/       # Implemented in Stage 2
  ml/             # Stage 5
  api/            # Stage 6
backend/tests/
frontend/         # Next.js starts in Stage 7
migrations/       # Implemented in Stage 2
docs/
data/             # Original V1 snapshot, retained for reproducibility
figures/
```

Directories for future stages will be created with real implementations rather than empty scaffolding. Keep development on `atlas-v2`; avoid merging into the deployed branch until the full replacement is verified.

## Stages 5–10

K-means/DBSCAN evaluation and PCA run in a CPU-only batch. The read API depends on FastAPI and standard-library bundle decoding, not sklearn or PostgreSQL. Next.js exports four static routes and downloads either the full API bundle or identical local bytes. Both modes recalculate rankings from the same feature components and scenario factors, tested against Python. Native Canvas keeps sky/feature/PCA charts interactive without WebGL resources. The final CI, lockfiles and Vercel static configuration are ready; public account deployment remains unverified. See [DEPLOYMENT.md](DEPLOYMENT.md).
