-- Stable identities and immutable, content-addressed catalog snapshots.
CREATE TABLE catalog_snapshots (
    snapshot_id text PRIMARY KEY CHECK (snapshot_id ~ '^[0-9a-f]{64}$'),
    source_name text NOT NULL CHECK (length(btrim(source_name)) > 0),
    row_count integer NOT NULL CHECK (row_count > 0),
    imported_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE planets (
    pl_name text PRIMARY KEY CHECK (length(btrim(pl_name)) > 0)
);

-- V1 has no host-name column. Do not infer it from planet names.
CREATE TABLE host_stars (
    host_name text PRIMARY KEY CHECK (length(btrim(host_name)) > 0)
);

CREATE TABLE planetary_measurements (
    snapshot_id text NOT NULL REFERENCES catalog_snapshots(snapshot_id),
    pl_name text NOT NULL REFERENCES planets(pl_name),
    host_name text REFERENCES host_stars(host_name),
    pl_rade double precision CHECK (pl_rade > 0 AND pl_rade < 'Infinity'::float8),
    -- Preserve the archive's zero-flux records; exclude them from ratios later.
    pl_insol double precision CHECK (pl_insol >= 0 AND pl_insol < 'Infinity'::float8),
    pl_orbsmax double precision CHECK (pl_orbsmax > 0 AND pl_orbsmax < 'Infinity'::float8),
    -- Luminosity is already log10(L/L_sun); negative values are legitimate.
    st_lum double precision CHECK (st_lum > '-Infinity'::float8 AND st_lum < 'Infinity'::float8),
    st_teff double precision CHECK (st_teff > 0 AND st_teff < 'Infinity'::float8),
    pl_eqt double precision CHECK (pl_eqt > 0 AND pl_eqt < 'Infinity'::float8),
    PRIMARY KEY (snapshot_id, pl_name)
);

-- Composite parameters can differ between planet records sharing one host.
-- Preserve each row's stellar measurements rather than overwriting host values.
CREATE INDEX measurements_radius_idx ON planetary_measurements (snapshot_id, pl_rade);
CREATE INDEX measurements_flux_idx ON planetary_measurements (snapshot_id, pl_insol);
CREATE INDEX measurements_host_idx ON planetary_measurements (host_name);
CREATE INDEX snapshots_imported_idx ON catalog_snapshots (imported_at DESC, snapshot_id);
