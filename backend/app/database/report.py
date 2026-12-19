"""Inspect the database-backed catalog and original candidate ranking."""

from .connection import connect
from .queries import catalog_counts, latest_snapshot, ranked_candidates


def main() -> None:
    with connect() as conn:
        snapshot = latest_snapshot(conn)
        if snapshot is None:
            raise SystemExit("Import a catalog snapshot first.")
        snapshot_id = snapshot["snapshot_id"]
        print("Snapshot:", snapshot_id)
        print(catalog_counts(conn, snapshot_id))
        for row in ranked_candidates(conn, snapshot_id, limit=10):
            print(f"{row['pl_name']:<30} {row['earth_similarity_score']:.3f}")


if __name__ == "__main__":
    main()
