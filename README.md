# Atlas

Atlas is an interactive exoplanet analysis platform built with data from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/). Explore confirmed planets, compare their properties with Earth, and investigate patterns in the catalog.

[Live demo](https://atlas-plum-six.vercel.app/) · [Original Streamlit version](https://exploringexoplanets.streamlit.app/)

## Analysis

- Ingest NASA TAP records into PostgreSQL with schema validation, idempotent imports and SHA-256 snapshot IDs.
- Screen candidates and rank Earth similarity with adjustable weights, missing-data coverage and 128 weight-sensitivity scenarios.
- Log-transform and standardize four planetary/stellar features; compare K-means and DBSCAN using silhouette, coverage and subsample stability.
- Visualize PCA, sky positions, flux consistency and catalog statistics; search, filter and export records.

December 2026 snapshot: **6,488 planets**, 39 screened candidates and 5,775 eligible for clustering. Selected K-means (k=2): silhouette 0.418, mean subsample ARI 0.993; two PCA components explain 82.46% of transformed variance.

The public frontend uses a complete, precomputed dataset; the FastAPI service and PostgreSQL refresh pipeline can also run locally. The weekly refresh workflow is configured but requires this branch to be the repository default.

**Stack:** Python, Pandas, NumPy, scikit-learn, PostgreSQL, FastAPI, Next.js, TypeScript

## Getting started

Requires Node.js 22 or newer.

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. The application includes the published catalog and runs without a database or API key.

To run the optional API (Python 3.12), from the repository root:

```bash
python -m pip install -r backend/requirements-api.txt
python -m uvicorn backend.app.api.main:app --port 8000
```

Set `NEXT_PUBLIC_ATLAS_API_URL=http://127.0.0.1:8000` before starting the frontend to use the API. Interactive API docs are at http://127.0.0.1:8000/docs.

## Project structure

| Directory | Purpose |
| --- | --- |
| `backend/` | Data ingestion, analysis, clustering, and API |
| `frontend/` | Next.js web application |
| `migrations/` | PostgreSQL schema |
| `data/` | Source data and published snapshots |
| `docs/` | Development and methodology |

## Data and methodology

Atlas screens candidates using radius and stellar flux, then ranks them with radius, flux, mass and equilibrium temperature. Neither similarity scores nor cluster membership prove habitability.

- [Methodology](docs/METHODOLOGY.md)
- [Database, refresh, tests, and deployment](docs/DEVELOPMENT.md)
- [API reference](docs/API.md)

Homepage artwork is AI-generated and illustrative, not an observed exoplanet.

Developed by Abdirahman Ahmed.
