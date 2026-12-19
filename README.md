# Atlas

Atlas is an interactive exoplanet analysis platform built with data from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/). Explore confirmed planets, compare their properties with Earth, and investigate patterns in the catalog.

The original Streamlit version is available [here](https://exploringexoplanets.streamlit.app/). This branch contains the Next.js version.

## Features

- Search, filter, and export the full exoplanet catalog.
- Explore sky positions, planetary properties, and clusters in an interactive observatory.
- Rank candidates using adjustable feature weights and inspect score uncertainty.
- Refresh NASA data through a PostgreSQL-backed pipeline.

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

The published December 2026 snapshot contains 6,488 planets. Atlas uses radius and stellar flux to screen candidates, then ranks them using radius, flux, mass, and equilibrium temperature. Similarity scores are not probabilities of habitability.

- [Methodology](docs/METHODOLOGY.md)
- [Database, refresh, tests, and deployment](docs/DEVELOPMENT.md)
- [API reference](docs/API.md)

Homepage artwork is AI-generated and illustrative, not an observed exoplanet.

Developed by Abdirahman Ahmed.
