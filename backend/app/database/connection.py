"""Open explicit database connections without provisioning infrastructure."""

import os

import psycopg


def connect(database_url: str | None = None) -> psycopg.Connection:
    url = database_url or os.environ.get("ATLAS_DATABASE_URL")
    if not url:
        raise ValueError("Set ATLAS_DATABASE_URL to your local PostgreSQL connection URL.")
    return psycopg.connect(url, autocommit=True, connect_timeout=5)
