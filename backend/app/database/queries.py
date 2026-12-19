"""Parameterized catalog queries for the future read API."""

import math

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from backend.app.preprocessing.screening import MAX_RADIUS, MIN_INSOLATION, MAX_INSOLATION

SORT_COLUMNS = {"name": "pl_name", "radius": "pl_rade", "flux": "pl_insol",
                "temperature": "pl_eqt", "score": "earth_similarity_score"}
SCORE = "abs(pl_rade - 1.0) + abs(pl_insol - 1.0)"


def latest_snapshot(conn: psycopg.Connection) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute("""
            SELECT snapshot_id, source_name, row_count, imported_at
            FROM catalog_snapshots ORDER BY imported_at DESC, snapshot_id LIMIT 1
        """).fetchone()


def catalog_counts(conn: psycopg.Connection, snapshot_id: str) -> dict:
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute("""
            SELECT count(*) AS total,
                   count(*) FILTER (WHERE pl_rade IS NOT NULL AND pl_insol IS NOT NULL) AS valid,
                   count(*) FILTER (WHERE pl_rade <= %s AND pl_insol IS NOT NULL) AS rocky,
                   count(*) FILTER (WHERE pl_rade <= %s AND pl_insol BETWEEN %s AND %s) AS candidates
            FROM planetary_measurements WHERE snapshot_id = %s
        """, (MAX_RADIUS, MAX_RADIUS, MIN_INSOLATION, MAX_INSOLATION, snapshot_id)).fetchone()


def list_planets(
    conn: psycopg.Connection, snapshot_id: str, *, search: str = "",
    max_radius: float | None = None, min_flux: float | None = None,
    max_flux: float | None = None, candidates_only: bool = False,
    sort: str = "name", descending: bool = False, limit: int = 50, offset: int = 0,
) -> list[dict]:
    if sort not in SORT_COLUMNS:
        raise ValueError(f"Unsupported sort: {sort}")
    if not isinstance(limit, int) or not isinstance(offset, int) or not 1 <= limit <= 500 or offset < 0:
        raise ValueError("Expected 1 <= limit <= 500 and offset >= 0")
    if len(search) > 200:
        raise ValueError("Search must be at most 200 characters")
    for value in (max_radius, min_flux, max_flux):
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError("Filter bounds must be finite and nonnegative")
    if min_flux is not None and max_flux is not None and min_flux > max_flux:
        raise ValueError("Minimum flux cannot exceed maximum flux")

    conditions = [sql.SQL("snapshot_id = %s")]
    params = [snapshot_id]

    if search:
        # Literal case-insensitive substring, not a wildcard pattern.
        conditions.append(sql.SQL("strpos(lower(pl_name), lower(%s)) > 0"))
        params.append(search)
    for column, op, value in [
        ("pl_rade", "<=", max_radius), ("pl_insol", ">=", min_flux), ("pl_insol", "<=", max_flux)
    ]:
        if value is not None:
            conditions.append(sql.SQL("{} {} %s").format(sql.Identifier(column), sql.SQL(op)))
            params.append(value)
    if candidates_only:
        conditions.append(sql.SQL("pl_rade <= %s AND pl_insol BETWEEN %s AND %s"))
        params.extend((MAX_RADIUS, MIN_INSOLATION, MAX_INSOLATION))

    query = sql.SQL("""
        SELECT pl_name, host_name, pl_rade, pl_insol, pl_orbsmax, st_lum, st_teff, pl_eqt,
               {} AS earth_similarity_score
        FROM planetary_measurements
        WHERE {}
        ORDER BY {} {} NULLS LAST, pl_name ASC
        LIMIT %s OFFSET %s
    """).format(
        sql.SQL(SCORE), sql.SQL(" AND ").join(conditions),
        sql.Identifier(SORT_COLUMNS[sort]), sql.SQL("DESC" if descending else "ASC"),
    )
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute(query, [*params, limit, offset]).fetchall()


def ranked_candidates(conn: psycopg.Connection, snapshot_id: str, *, limit: int = 50, offset: int = 0) -> list[dict]:
    return list_planets(conn, snapshot_id, candidates_only=True, sort="score", limit=limit, offset=offset)


def planet_profile(conn: psycopg.Connection, snapshot_id: str, name: str) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute("""
            SELECT pl_name, host_name, pl_rade, pl_insol, pl_orbsmax, st_lum, st_teff, pl_eqt
            FROM planetary_measurements WHERE snapshot_id = %s AND pl_name = %s
        """, (snapshot_id, name)).fetchone()


def read_catalog(conn: psycopg.Connection, snapshot_id: str):
    """Return a full snapshot to the existing Pandas/NumPy analytical pipeline."""
    import pandas as pd

    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute("""
            SELECT pl_name, pl_rade, pl_insol, pl_orbsmax, st_lum, st_teff, pl_eqt
            FROM planetary_measurements WHERE snapshot_id = %s ORDER BY pl_name
        """, (snapshot_id,)).fetchall()
    columns = ["pl_name", "pl_rade", "pl_insol", "pl_orbsmax", "st_lum", "st_teff", "pl_eqt"]
    frame = pd.DataFrame.from_records(rows, columns=columns)
    # PostgreSQL NULL becomes None; ensure even entirely missing numeric columns
    # retain the numeric dtype expected by NumPy.
    for column in columns[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype(float)
    return frame


def read_analytics_catalog(conn: psycopg.Connection, snapshot_id: str):
    """Feed the same V2 engine from PostgreSQL or the portable publication."""
    import pandas as pd

    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute("""
            SELECT m.pl_name, m.host_name AS hostname, m.pl_rade, m.pl_insol,
                   m.pl_orbsmax, m.st_lum, m.st_teff, m.pl_eqt,
                   d.pl_bmasse, d.pl_bmassprov, d.pl_orbper, d.pl_orbeccen,
                   d.st_mass, d.st_rad, d.sy_dist, d.ra, d.dec, d.disc_year,
                   d.discoverymethod, d.pl_radeerr1, d.pl_radeerr2,
                   d.pl_insolerr1, d.pl_insolerr2, d.pl_radelim, d.pl_insollim
            FROM planetary_measurements m LEFT JOIN planetary_details d
              ON m.snapshot_id = d.snapshot_id AND m.pl_name = d.pl_name
            WHERE m.snapshot_id = %s ORDER BY m.pl_name
        """, (snapshot_id,)).fetchall()
    columns = ["pl_name", "hostname", "pl_rade", "pl_insol", "pl_orbsmax", "st_lum",
               "st_teff", "pl_eqt", "pl_bmasse", "pl_bmassprov", "pl_orbper", "pl_orbeccen",
               "st_mass", "st_rad", "sy_dist", "ra", "dec", "disc_year", "discoverymethod",
               "pl_radeerr1", "pl_radeerr2", "pl_insolerr1", "pl_insolerr2", "pl_radelim", "pl_insollim"]
    frame = pd.DataFrame.from_records(rows, columns=columns)
    for column in set(columns) - {"pl_name", "hostname", "pl_bmassprov", "discoverymethod"}:
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype(float)
    return frame
