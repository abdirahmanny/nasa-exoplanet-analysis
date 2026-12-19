# Automated catalog ingestion

Stage 3 uses the public [NASA Exoplanet Archive TAP service](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) and the [PSCompPars column definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html). No API key or inference provider is used. Composite fields may come from different publications; their co-occurrence is not evidence of physical consistency.

## Refresh locally

With the same local database setup as Stage 2:

```bash
python -m pip install -r backend/requirements-db.txt
python -m backend.app.ingestion
```

The command applies migrations and issues a count query followed by an explicitly ordered CSV query. The selected fields include all V1 measurements, host, mass estimate/provenance, orbital period/eccentricity, stellar mass/radius, distance, RA/Dec, discovery year/method, radius and insolation errors and limit flags. Missing numerical measurements remain null. The archive's best mass estimate may be inferred rather than measured: consult its provenance.

Three attempts at most, 30-second socket timeout, exponential retry delays, and a 16 MiB response ceiling bound HTTP retrieval. Only transient HTTP/network failures are retried. Validation rejects malformed or duplicate rows, missing required headers/host identity, nonfinite or out-of-range values, discrepancies with the count query and a catalog decline of more than 10% against the larger of historical and previously published counts. The two separate queries are not an upstream transaction: a legitimate intervening catalog update may require retrying the refresh.

## Storage and fallback

- Canonical CSV content is sorted by planet name and hashed with SHA-256. PostgreSQL transactionally imports the catalog, extended typed details and successful run log. Repeated imports do not duplicate snapshots or measurements.
- `data/published/snapshot.json.gz` contains the complete canonical CSV, query, schema version, fetched time, SHA-256, and null coverage / screening counts. `load_published` verifies the checksum, row counts and metadata. The file is atomically replaced only after database commit. A previous snapshot is reimported when bootstrapping an ephemeral database.
- `data/published/runs.json` retains the most recent 30 refresh outcomes. Failed fetches, invalid data and transactional failures leave the previous published catalog untouched. If file publication fails after database commit, the history records `publication_failed`; PostgreSQL correctly records successful ingestion. Persistent PostgreSQL retains ingestion history; ephemeral CI retains the portable history file.
- The original checked-in CSV and the legacy UI remain untouched. Stage 4 and later components can load the new complete artifact; it is not yet serving the live V1 dashboard.

## Scheduling

The proposed workflow runs once a week on a standard public-repository GitHub-hosted runner, using a PostgreSQL service for one bounded job. It skips private repositories and non-default branches, commits only the publication directory, and fails visibly after recording a failed refresh. Scheduled jobs start only when the workflow is present on the default branch and Actions is enabled with suitable repository permissions. No paid runner, hosted database, or separately stored CI artifact is required. No schedule is active on the isolated V2 branch.

## Live verification

On December 18, 2026 an actual NASA TAP retrieval returned 6,488 records and 4,877 unique explicit hosts. 5,844 records have both radius and insolation. The compressed complete snapshot is approximately 408 KiB. Its canonical CSV SHA-256 is `2bcff9fef16300ea5031a4a40a9d5b33d70b4eb1099c3f284b67c9e35733104f`. The data-quality report supplies the exact per-column missing counts, including 50 missing radius and 605 missing insolation values. These are snapshot-specific counts, not claims of habitability.

All 22 database/ingestion tests and 10 original analytical tests passed against a temporary PostgreSQL 16.2 server and Python 3.12. Tests simulate transient outages, truncated results, schema errors, size limits and database rejection; the prior publication survives failed batches. Actual NASA retrieval and PostgreSQL import passed. The scheduled hosted workflow has not been run; the default branch remains V1.
