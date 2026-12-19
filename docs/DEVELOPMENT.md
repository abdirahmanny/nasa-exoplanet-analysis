# Development

Atlas uses a batch pipeline rather than training models or querying NASA on each request.

```text
NASA TAP → PostgreSQL → Python analytics and clustering
                            ↓
                   Published gzip bundle
                       ↙          ↘
                  FastAPI       Next.js
```

## Local database and refresh

From the repository root, with Python 3.12 and Docker Compose:

```bash
docker compose up -d --wait
python -m pip install -r backend/requirements-db.txt -r backend/requirements-ml.txt
export ATLAS_DATABASE_URL=postgresql://atlas:atlas_dev@127.0.0.1:5433/atlas
python -m backend.app.database.seed
python -m backend.app.api.refresh_all
```

In PowerShell, set the connection string using:

```powershell
$env:ATLAS_DATABASE_URL = "postgresql://atlas:atlas_dev@127.0.0.1:5433/atlas"
```

These credentials are for local development only. The refresh publishes the catalog, clusters, and browser bundle to `data/published/`. Run `docker compose down` to stop PostgreSQL (the volume is retained).

The refresh workflow runs weekly when present on the default branch of a public repository. It uses a temporary PostgreSQL service and commits publication updates.

## Analysis

```bash
python -m backend.app.database.report
python -m backend.app.analytics.report
python -m backend.app.analytics.report --weights 30 40 15 15 --output reports/analysis.json
python -m backend.app.ml.train
```

Weights are ordered radius, flux, mass, temperature. Use the full refresh command to keep all published artifacts synchronized after fetching new data.

## Tests

```bash
python -m pip install -r backend/requirements-test.txt
python -m unittest discover -s backend/tests -v
python -m unittest discover -s backend/tests_api -v
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run test:parity
npm --prefix frontend run typecheck
```

For database tests, set `ATLAS_TEST_DATABASE_URL` to a disposable local database and run `python -m unittest discover -s backend/tests_db -v`.

For browser tests:

```bash
export NEXT_PUBLIC_ATLAS_API_URL=http://127.0.0.1:8766
npm --prefix frontend run build
python -m playwright install chromium
python frontend/tests/e2e.py
```

Use the equivalent `$env:` assignments on PowerShell. The E2E script starts local static and API servers and tests both API and offline snapshot modes.

## Deployment

Build with `npm --prefix frontend run build`. The static export is in `frontend/out` and includes the entire catalog. The root `vercel.json` configures a static Vercel deployment; use a separate Hobby project with `atlas-v2` as its production branch. Confirm free-plan availability before deploying. The optional API can run separately, but is not required for the frontend.

## Legacy Streamlit version

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
python analysis.py --no-show
```
