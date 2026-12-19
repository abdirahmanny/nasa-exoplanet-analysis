# Atlas V2 roadmap

Each stage starts with an implementation summary and acceptance criteria. The owner authorized stages 5–10 to proceed without additional approvals. Each ends with tests and a report of what actually changed. Do not present planned work as completed on a resume.

| Stage | Deliverable | Acceptance gate |
| --- | --- | --- |
| 1 | Architecture and refactor | Shared analysis; unchanged V1 results; core offline tests; isolated branch; design and zero-cost decisions documented |
| 2 | Database engineering | PostgreSQL migrations, constraints, indexes, deterministic keys, integration tests; no paid hosting |
| 3 | Automated ingestion | NASA TAP retrieval, validation, idempotent upserts, quality/run logs; bounded retries; failed batches preserve last successful snapshot |
| 4 | Analytical engine | Explainable multi-feature ranking, V1 comparison, weight sensitivity and uncertainty where supported; test missing and boundary data |
| 5 | Machine learning | CPU-only batch clustering and PCA; evaluate alternative models, silhouette and stability; interpretable cluster profiles |
| 6 | API layer | FastAPI read endpoints, pagination/filter validation, consistent snapshot serving, full-data fallback, integration tests and resource benchmarks |
| 7 | Frontend foundation | Next.js/TypeScript routing, shared components/data contract, existing palette, accessible/responsive navigation |
| 8 | Cinematic homepage | Original space imagery, central research question, subtle animation and performance/reduced-motion checks |
| 9 | Explorer and observatory | Complete catalog, profiles, rankings controls, interactive sky and feature maps, model and ETL analytics, responsive design |
| 10 | Production readiness | End-to-end and regression tests, dependency locking and CI, zero-cost/feature-parity checks, deployment, measured results and documentation |

## Scope boundaries

- No LLM APIs, paid external data, GPU infrastructure, streaming compute or distributed queue system for this small structured dataset.
- No chargeable infrastructure or mandatory paid accounts. Do not activate billing or upgrades to make a stage pass.
- No frontend rewrite until the backend contracts and core data model are ready.
- Do not make up measurements, discovery metadata, sky positions, performance claims or ML quality scores.
- All planetary images must be clearly illustrative unless a legitimate observation is sourced and attributed.

## Stage 1 baseline

Historical fixture: 6,451 input rows, 5,816 valid screening rows, 1,440 radius-filtered rows, 39 candidates and 5,552 insolation comparisons. The best V1 candidate and all 39 ranks match the checked-in dataset; relative discrepancies reproduce the historical mean and median. The 10 offline unit tests and CLI/chart smoke test passed with Python 3.12, Pandas 2.2.3 and NumPy 2.3.5. Streamlit and Plotly were not installed in the test environment; the legacy dashboard's syntax and data pipeline were checked, but browser rendering remains to be verified.

## Stage 2 verification

Implemented PostgreSQL migrations, stable planet/explicit host keys, snapshot IDs,
integrity constraints and indexes, transactional CSV import, and parameterized
queries. PostgreSQL 16.2 was exercised locally using a temporary bundled server
because Docker is unavailable in the execution environment. All 14 database-suite
tests (10 real PostgreSQL tests and 4 parser tests) and all 10 Stage 1 tests passed.
SQL returned 6,451 records, 5,816 valid, 1,440 rocky and 39 candidates; every candidate
score matched the V1 fixture. Failed inserts rolled back and repeat imports
did not change row counts or the original import timestamp.

Docker Compose configuration is supplied for development but its container
startup was not exercised here. No hosted database or paid resources were created.
The historical CSV has no host names: those relationships remain NULL until Stage 3
adds explicit archive host identifiers. Live NASA retrieval, scheduling, run logs,
and published snapshots are out of scope for Stage 2.

## Stage 3 verification

Live NASA TAP ingestion retrieved 6,488 planets across 4,877 explicit host stars
on December 18, 2026. Extended archive fields, strict validation, checksummed
portable compressed snapshots, transactional idempotent import, and bounded
refresh history are implemented. All 22 database/ingestion tests and 10 original
analytical tests passed. A weekly public-runner workflow is prepared but has
not run on GitHub and remains inactive on the V2 branch. See [INGESTION.md](INGESTION.md).

## Stage 4 verification

Implemented bounded multiplicative feature similarity, normalized configurable
weights, coverage-aware rankings, partial uncertainty bounds, deterministic
weight sensitivity and same-snapshot V1 comparison. Every catalog record is
retained. The portable report identifies the source and model version; the
PostgreSQL query supplies the same inputs. All 26 offline and 23 database-suite
tests passed, including SQL/file parity across all 6,488 records. The model is
an exploratory heuristic rather than a validated habitability score.
See [ANALYTICS.md](ANALYTICS.md).

## Stage 5 verification

CPU-only K-means and DBSCAN comparison, PCA, profiles, silhouette and subsample ARI stability implemented. 5,775 eligible records; selected K-means k=2, silhouette 0.4179, mean ARI 0.9927. DBSCAN did not pass acceptance. 30 offline tests passed. See [ML.md](ML.md).

## Stage 6 verification

Read-only FastAPI, bounded catalog pagination/filters, profile, ranking, cluster and quality endpoints and a coherent compressed full-data bundle. Three API tests passed; lightweight rank serving matches NumPy scores and sensitivity across default and custom weights. See [API.md](API.md).

## Stage 7 verification

Next.js 16.5.3/React 19/TypeScript static export, responsive navigation, shared complete-data provider, optional API with bounded-timeout local fallback, browser rank calculations, and two data unit tests. Typecheck and production build passed. Browser launch using the system Chromium wrapper was blocked by a missing executable; full interaction checks are deferred to Stage 10.

## Stage 8 verification

Original cinematic horizon artwork, responsive research-question hero, decorative CSS stars/orbits/comet with reduced-motion support, real snapshot totals and ranked candidate cards. Static build, desktop and mobile browser load/navigation and screenshots verified. See [DESIGN.md](DESIGN.md).

## Stage 9 verification

Full explorer and observatory implemented, including interactive sky/feature/PCA views, profiles, weights, partial uncertainty and sensitivity, model trials, discovery statistics, pipeline status, CSV export and methodology. Typecheck, static build and browser interaction checks passed; desktop/mobile screenshots inspected.

## Stage 10 verification

Locked frontend and Python dependencies, public-only bounded CI, cross-language API/browser score parity, full derived-publication rollback, real API and forced-offline browser E2E, measured local benchmarks, and Vercel static deployment configuration. 61 Python/TypeScript tests plus browser smoke passed; actual live full refresh took 14.3 seconds. First hosted [GitHub Actions CI run](https://github.com/abdirahmanny/nasa-exoplanet-analysis/actions/runs/50446990266) passed. Public hosting and scheduled default-branch activation require verified Hobby account access and deliberate V1 migration; no paid resources were provisioned. See [DEPLOYMENT.md](DEPLOYMENT.md).
