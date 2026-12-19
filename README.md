# Atlas

Atlas is an exoplanet analytics project using NASA Exoplanet Archive data to explore which discovered worlds have Earth-like measurements. Its screening score is an exploratory heuristic, not a validated assessment of habitability.

**Live V1:** [Exoplanet Explorer](https://exploringexoplanets.streamlit.app/).

V2 is being developed on `atlas-v2`. Stage 1 extracts the existing analysis into reusable Python code. PostgreSQL, scheduled ingestion, ML, FastAPI and the redesigned Next.js frontend are planned, not yet implemented.

## Run the existing application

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
