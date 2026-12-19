# Atlas V2 roadmap

Each stage starts with an implementation proposal, acceptance criteria and user approval before work proceeds. Each ends with tests and a report of what actually changed. Do not present planned work as completed on a resume.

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
