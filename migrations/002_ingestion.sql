-- Archive fields unavailable in the original historical CSV remain absent.
CREATE TABLE planetary_details (
    snapshot_id text NOT NULL,
    pl_name text NOT NULL,
    pl_bmasse double precision CHECK (pl_bmasse > 0 AND pl_bmasse < 'Infinity'::float8),
    pl_bmassprov text,
    pl_orbper double precision CHECK (pl_orbper > 0 AND pl_orbper < 'Infinity'::float8),
    pl_orbeccen double precision CHECK (pl_orbeccen BETWEEN 0 AND 1),
    st_mass double precision CHECK (st_mass > 0 AND st_mass < 'Infinity'::float8),
    st_rad double precision CHECK (st_rad > 0 AND st_rad < 'Infinity'::float8),
    sy_dist double precision CHECK (sy_dist >= 0 AND sy_dist < 'Infinity'::float8),
    ra double precision CHECK (ra BETWEEN 0 AND 360),
    dec double precision CHECK (dec BETWEEN -90 AND 90),
    disc_year integer CHECK (disc_year > 0),
    discoverymethod text,
    pl_radeerr1 double precision CHECK (pl_radeerr1 >= 0 AND pl_radeerr1 < 'Infinity'::float8),
    pl_radeerr2 double precision CHECK (pl_radeerr2 <= 0 AND pl_radeerr2 > '-Infinity'::float8),
    pl_insolerr1 double precision CHECK (pl_insolerr1 >= 0 AND pl_insolerr1 < 'Infinity'::float8),
    pl_insolerr2 double precision CHECK (pl_insolerr2 <= 0 AND pl_insolerr2 > '-Infinity'::float8),
    pl_radelim smallint CHECK (pl_radelim IN (-1, 0, 1)),
    pl_insollim smallint CHECK (pl_insollim IN (-1, 0, 1)),
    PRIMARY KEY (snapshot_id, pl_name),
    FOREIGN KEY (snapshot_id, pl_name) REFERENCES planetary_measurements(snapshot_id, pl_name)
);

CREATE TABLE ingestion_runs (
    run_id uuid PRIMARY KEY,
    source_query text NOT NULL,
    started_at timestamptz NOT NULL,
    finished_at timestamptz NOT NULL,
    status text NOT NULL CHECK (status IN ('success', 'failed')),
    snapshot_id text REFERENCES catalog_snapshots(snapshot_id),
    quality jsonb,
    error text,
    CHECK (finished_at >= started_at),
    CHECK ((status = 'success' AND snapshot_id IS NOT NULL AND quality IS NOT NULL AND error IS NULL)
        OR (status = 'failed' AND snapshot_id IS NULL AND error IS NOT NULL))
);
CREATE INDEX ingestion_runs_finished_idx ON ingestion_runs (finished_at DESC);
