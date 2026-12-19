# Stage 2: PostgreSQL catalog

## Schema

| Table | Key | Role |
| --- | --- | --- |
| catalog_snapshots | snapshot_id | SHA-256 of the imported CSV bytes, source filename, original import date and expected row count |
| planets | pl_name | Stable archive planet-name identity |
| host_stars | host_name | Explicit host identity when reported by the source |
| planetary_measurements | snapshot_id, pl_name | Each planet's observed/composite measurements at a specific snapshot |
| schema_migrations | version | Applied SQL migration checksum and timestamp |

Planet names are unique within the current NASA composite catalog. They are not claimed to be immutable external IDs across naming corrections. Stage 3 will handle source metadata and future catalog changes explicitly.

A measurement belongs to one snapshot and one planet; the host reference is nullable. Stellar measurements remain on that snapshot's planet record because composite NASA records can use differing stellar estimates even for the same host. The seven-column V1 CSV does not identify hosts, so no host records are fabricated. Optional explicitly supplied `hostname` values are supported.

Radius, orbital distance, and temperatures must be positive when available; recorded insolation may equal zero (required to preserve the original archive data). Luminosity is stored in log10 solar units and can be negative. NULL represents unknown values. Non-finite numbers are rejected. These structural checks do not prove that measurements are astrophysically accurate.

## Data lifecycle

1. Apply sorted SQL migrations inside a transaction. Advisory locking serializes migrations; checksums detect later modifications.
2. Read and validate the raw CSV; reject missing columns, malformed input, duplicate planet names and invalid numerical values.
3. Hash the exact source bytes. Begin an atomic database transaction and acquire the import advisory lock.
4. Insert snapshot metadata if its hash is new. Upsert stable identities and insert the snapshot's measurements. Reimporting identical source bytes returns the same snapshot ID without rewriting measurements or timestamps.
5. Verify row count before commit. Any insertion or integrity failure rolls back the snapshot and its identity rows.

Each changed input creates a new immutable-by-import-policy snapshot rather than overwriting or deleting prior measurements. PostgreSQL is the primary working data store for V2 batch analytics. The original CSV is a reproducible initial input, not a new live feed. Database-side publication and refresh history arrive in Stage 3.

## Query contract

- Latest snapshot: order by import timestamp and deterministic snapshot identifier.
- Profile: exact planet name within a snapshot.
- Catalog exploration: literal case-insensitive search, numeric bounds, allowlisted ordering, bounded pagination (up to 500 rows), NULLs last; name resolves tied sort keys.
- Counts and rankings: standard V1 cutoff constants are shared with Python. SQL independently computes the V1 two-feature score; tests compare every score with the committed regression fixture.
- Batch analysis: load the full snapshot into a numerical DataFrame for the shared NumPy/Pandas functions.

Indexes on snapshot + radius and snapshot + flux support common filters; a host index supports future host-based exploration. No claim is made about query-speed improvement until benchmarking. At this scale PostgreSQL may legitimately prefer a sequential scan.

All public-facing requests in a later stage will validate that their snapshot exists. These are internal queries with explicit snapshot IDs, not exposed HTTP endpoints.

## Local setup and verification

Use the root README commands for the loopback-only Docker Compose database. The default credentials are local development defaults, never production credentials. No secret or cloud connection string is committed.

Verification used an actual standalone PostgreSQL 16.2 process from a temporary local package installation (the Docker executable was unavailable). That server was stopped after checks; the application does not require that package. Docker Compose specifies PostgreSQL 16, but starting the container was not tested here.

| Check | Result |
| --- | --- |
| Stage 1 regression tests | 10 passed |
| Stage 2 database tests | 10 passed |
| Stage 2 parser tests | 4 passed |
| All 6,451 original rows loaded | Passed |
| Same candidate counts and scores | Passed |
| Repeat import and migration | Passed |
| Atomic failure rollback | Passed |
| Changed snapshot preserves old records | Passed |
| Integrity constraints and bounded search | Passed |

No cloud database was created and no paid hosting was used.
