# Atlas

Atlas is an exoplanet analytics project using NASA Exoplanet Archive data to explore which discovered worlds have Earth-like measurements. Its screening score is an exploratory heuristic, not a validated assessment of habitability.

**Live V1:** [Exoplanet Explorer](https://exploringexoplanets.streamlit.app/).

**Atlas V2** is implemented on the `atlas-v2` branch: validated NASA ingestion, PostgreSQL, an explainable weighted analytical engine, CPU clustering/PCA, a read-only FastAPI service, and a complete responsive Next.js observatory. All 6,488 published records are available without a hosted API. The legacy `main` deployment is unchanged.

![Atlas V2 cinematic homepage](docs/screenshots/homepage.webp)

![Atlas V2 interactive observatory](docs/screenshots/observatory.webp)

## Quick start — V2

```bash
git switch atlas-v2
git pull --ff-only
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. No API key or hosted service required.

- **Explorer:** search, filter, sort, paginate and export the full catalog.
- **Observatory:** real RA/Dec sky positions, feature scatter, PCA, selected profiles, configurable weights, uncertainty, ranking stability, model evaluation and ingestion history.
- **Backend:** NASA TAP refresh → transactional PostgreSQL → CPU batch analytics/ML → versioned compressed publication → FastAPI or full browser snapshot.
- **Verified:** 61 Python/TypeScript tests plus desktop/mobile browser checks, [passing GitHub Actions CI](https://github.com/abdirahmanny/nasa-exoplanet-analysis/actions/runs/50446990266), and actual full live NASA refresh. See [deployment and verification](docs/DEPLOYMENT.md).

Public V2 hosting is prepared; Vercel requires account sign-in before deployment. Existing V1 stays live. The screenshots above are from the tested static production build.

## Run the legacy Streamlit application

From the repository root, using Python 3.12:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Regenerate the ranked CSV and static Matplotlib charts:

```bash
python analysis.py --no-show
```

The application automatically derives its rankings from the raw checked-in CSV. The exported ranked CSV is retained for offline analysis and as a V1 regression fixture.

## Run the core tests

```bash
python -m pip install -r backend/requirements.txt
python -m unittest discover -s backend/tests -v
```

Tests do not require network access, an API key, a database or any UI dependencies.

## Run the PostgreSQL catalog

Use Docker Desktop or another local Docker Compose installation. No hosted database is required.

```powershell
docker compose up -d --wait
python -m pip install -r backend/requirements-db.txt
$env:ATLAS_DATABASE_URL = "postgresql://atlas:atlas_dev@127.0.0.1:5433/atlas"
python -m backend.app.database.seed
python -m backend.app.database.report
$env:ATLAS_TEST_DATABASE_URL = $env:ATLAS_DATABASE_URL
python -m unittest discover -s backend/tests_db -v
```

On macOS/Linux, use `export ATLAS_DATABASE_URL=postgresql://atlas:atlas_dev@127.0.0.1:5433/atlas` and `export ATLAS_TEST_DATABASE_URL="$ATLAS_DATABASE_URL"` instead of the PowerShell assignments. The connection string is for the loopback-only development container. Set `ATLAS_DEV_DB_PASSWORD` and `ATLAS_DEV_DB_PORT` before first startup to customize it; use matching values in the URL.

The seed command applies migrations and imports the checked-in CSV. Rerunning it is safe. The report runs SQL queries against PostgreSQL, not the exported ranking CSV. Tests create and remove only their own isolated schema; use a disposable local database. Stop the container with `docker compose down` (the volume is retained).

See [Database design and verification](docs/DATABASE.md). The existing Streamlit interface still reads the local snapshot until the new API and frontend are integrated.

## Refresh NASA data

With the database environment configured as above, run `python -m backend.app.ingestion`. The validated full catalog is published locally in `data/published/snapshot.json.gz` with run history alongside it. See [Ingestion and recovery](docs/INGESTION.md) for the query, quality checks, and zero-cost scheduled workflow.

## Run the V2 analytical engine

```bash
python -m backend.app.analytics.report
python -m backend.app.analytics.report --weights 30 40 15 15 --output reports/analysis.json
```

The report computes scores from the verified full publication, with missingness coverage, partial uncertainty bounds, V1 comparison and reproducible weight scenarios. Add `--include-catalog` to export every planet. See [Analytical engine](docs/ANALYTICS.md) for the model assumptions and verification.

## Train clustering models

```bash
python -m pip install -r backend/requirements-ml.txt
python -m backend.app.ml.train
```

See [ML methodology and results](docs/ML.md). The complete model publication is bundled for offline serving.

## Run the read API

```bash
python -m pip install -r backend/requirements-api.txt
python -m uvicorn backend.app.api.main:app --host 127.0.0.1 --port 8000
```

Visit http://127.0.0.1:8000/docs. See [API design](docs/API.md); no database or ML dependency is needed by the serving process. To refresh the entire V2 publication, install the database and ML requirements and run `python -m backend.app.api.refresh_all`.

## Run the V2 frontend

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. The complete bundled data works without the API.

## Original snapshot results

| Metric | Value |
| --- | --- |
| Catalog records | 6,451 |
| Records with radius and insolation | 5,816 |
| Radius-screened | 1,440 |
| Radius and insolation screened | 39 |
| Best-ranked candidate | Teegarden's Star b (0.130) |
| Records eligible for insolation comparison | 5,552 |
| Mean absolute relative discrepancy | 43.57% |
| Median absolute relative discrepancy | 3.96% |

These are historical snapshot statistics, not the current count of confirmed exoplanets. The original source is [NASA's Planetary Systems Composite Parameters table](https://exoplanetarchive.ipac.caltech.edu/docs/API_PSCompPars_columns.html).

## V2 plan

- [Architecture and migration](docs/ARCHITECTURE.md)
- [Stage-by-stage roadmap](docs/ROADMAP.md)
- [Visual design brief](docs/DESIGN.md)
- [Zero-cost deployment constraints](docs/ZERO_COST.md)

Developed by Abdirahman Ahmed.
