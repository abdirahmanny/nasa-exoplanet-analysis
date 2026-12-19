# Deployment and reproducibility

Atlas V2 is a complete static Next.js application plus a separate read-only FastAPI service, not a reduced demonstration. The static UI serves the same entire snapshot and performs weighted ranking, scenario statistics, search, charts, profiles and exports in the browser; the optional API serves the identical catalog. No paid API key, DB host, GPU, runtime ML, or serverless function is required for the public frontend.

## Run locally

Use Node 22+ and Python 3.12. From the repository root:

```powershell
git switch atlas-v2
git pull --ff-only
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. If you want to run the read API, in a separate terminal from the repository root:

```powershell
python -m pip install -r backend/requirements-api.txt
python -m uvicorn backend.app.api.main:app --host 127.0.0.1 --port 8000
```

Before starting Next.js, optionally set `$env:NEXT_PUBLIC_ATLAS_API_URL = "http://127.0.0.1:8000"` in PowerShell; use `export NEXT_PUBLIC_ATLAS_API_URL=http://127.0.0.1:8000` on POSIX shells. Unset to test full bundled mode. Changing the public environment variable requires rebuilding or restarting the dev server. Use HTTPS for a deployed remote API.

## Vercel Hobby deployment

The root `vercel.json` is configured to install locked frontend dependencies, build the static export and serve `frontend/out`. The entire source/ML snapshot is checked before build. No development DB, API environment variable or Python runtime is required. Do not create a paid team, add a credit card, use paid addons, or enable paid overages. Confirm your account's **Hobby** plan and available project/usage quotas before publishing; see [Vercel Hobby](https://vercel.com/docs/plans/hobby) and [build configuration](https://vercel.com/docs/project-configuration/vercel-json).

Safe first deployment from your local `atlas-v2` branch (repository root):

1. Confirm `git branch --show-current` prints `atlas-v2` and pull latest commits.
2. Run `npx vercel` and authenticate to your existing Hobby account. Choose a **new, separate project**, e.g. atlas-exoplanet-v2, not your V1 or any existing deployed application. Set root directory to the repository root. Keep framework Other and the committed build settings.
3. Inspect the preview URL and test homepage, explorer, observatory, methodology and exported data. With no API URL configured, the catalog snapshot mode is fully functional.
4. Only after verifying the correct project, run `npx vercel --prod`. If connecting Git integration for automatic deploys, set V2 project production branch to `atlas-v2` before production deployment; do not deploy the legacy `main` as V2. Confirm that data publications trigger rebuilds when appropriate.

No hosting project was created by the implementation. The Vercel dashboard redirected to sign-in, so hosted account plan, quota and deployment are not verified. The legacy Streamlit deployment is intentionally preserved. The optional FastAPI service can be deployed separately *only* after a free tier and quotas are confirmed; a public API host is not necessary to demonstrate the full product. The weekly ingestion workflow is inactive on this isolated branch because schedules run on the repository default branch. Enable it only when the production-branch migration is deliberately approved; manual full refresh works locally.

## Test and build

```powershell
python -m pip install -r backend/requirements-test.txt
python -m unittest discover -s backend/tests -v
# With local Postgres configured; see DATABASE.md
python -m unittest discover -s backend/tests_db -v
python -m unittest discover -s backend/tests_api -v
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run test:parity
npm --prefix frontend run typecheck
$env:NEXT_PUBLIC_ATLAS_API_URL = "http://127.0.0.1:8766"
npm --prefix frontend run build
python -m playwright install chromium
python frontend/tests/e2e.py
Remove-Item Env:NEXT_PUBLIC_ATLAS_API_URL
npm --prefix frontend run build
```

Set `ATLAS_TEST_DATABASE_URL` for real DB integration; tests create isolated schemas. The E2E script starts loopback static/API servers and verifies both live API and blocked-API behavior. On Linux CI, Playwright installs browser system dependencies as well. GitHub CI is guarded to public repos and standard runners, has a 15-minute timeout, and does not upload paid artifacts. The refresh workflow is likewise bounded, uses disposable PostgreSQL, and rolls back published files if derived output fails. Use the complete refresh procedure:

```powershell
python -m pip install -r backend/requirements-db.txt -r backend/requirements-ml.txt
python -m backend.app.api.refresh_all
```

A successful run republishes the source, clustering and serving bundle. An ingestion/derivation failure retains the previous valid catalog and model. Snapshot freshness is explicitly displayed; no request-time fallback to synthetic or reduced data.

## Measured results (local test environment)

- 30 core/ML tests, 25 database/ingestion tests, and 3 API tests passed; 3 TypeScript data/parity tests passed (61 total). Browser end-to-end smoke passed, including mobile navigation, selected profiles, filters, charts, weight reset, CSV downloads, reduced-motion behavior and forced API outage with the same complete catalog.
- Real live NASA full refresh on December 18, 2026: 6,488 planets, 14.3 s end-to-end, CPU model batch 0.986 s. Separate model run: 1.058 s, process peak RSS ~216 MiB (includes Python/numerical libraries). Results vary with hardware and network.
- Local FastAPI TestClient (not internet latency): one cold health ~147 ms; 30 cached catalog requests median ~5.74 ms, p95 ~7.91 ms; 30 default rankings median ~21.79 ms, p95 ~32.95 ms; 10 full-bundle responses median ~3.87 ms. Bundle 896,648 bytes compressed; complete static output ~1.79 MB uncompressed. This is local measurement, not a hosted SLA.
- npm production audit reported zero listed vulnerabilities at the time of the check. Dependencies are pinned/locked for reproducibility; not a guarantee of future security.
- Python PostgreSQL tests ran with a temporary real PostgreSQL 16.2 server. Docker was not available in the local execution environment. The first hosted [GitHub Actions CI run](https://github.com/abdirahmanny/nasa-exoplanet-analysis/actions/runs/50446990266) completed successfully with its PostgreSQL service and browser test. Vercel hosting and quota verification remain to be completed by account owner if account access is unavailable.

No paid resources were provisioned.
