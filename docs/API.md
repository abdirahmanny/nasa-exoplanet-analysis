# Read API and portable data contract

The read service loads `data/published/bundle.json.gz` with stdlib only. The API framework is the only serving dependency; no database, pandas, sklearn, external API or model training at runtime. Source snapshot and model artifact are validated for mutual identity before exporting. The compressed bundle includes all catalog rows, raw fields, prepared similarity components, error bounds, seeded sensitivity multipliers, V1 comparison, clustering/PCA/metrics and recent quality history. One file is the complete public data contract.

Run `python -m uvicorn backend.app.api.main:app --host 127.0.0.1 --port 8000` with `backend/requirements-api.txt`. Interactive docs at `/docs`.

- GET /health — snapshot and count.
- GET /v1/catalog — literal search, candidate-only, radius/flux bounds, allowlisted sort, 1–100 page size, offset.
- GET /v1/profile?name=… — measured fields, score components, missingness and default bounds.
- GET /v1/rankings?radius=.3&flux=.4&mass=.15&temperature=.15 — normalized configurable weights, scenario ranks.
- GET /v1/clusters — full PCA points, selected cluster labels, profiles and all evaluated trials.
- GET /v1/quality — fetched time, query, coverage, run history.
- GET /v1/bundle — gzip payload, explicitly application/gzip, cacheable for 300 seconds.

The UI can retrieve the bundle or use the identical full bundled file. Dynamic calculations use the same feature inputs and precomputed random factors, not a simplified demo. Refresh with `python -m backend.app.api.refresh_all` in a local database/ML environment. The weekly workflow invokes this full batch, derives artifacts off to the side, preserves previous published files on derivation failure and records the failure in status history when possible. This is not a transactional multi-file filesystem: public readers use the single atomic bundle and source/model readers verify snapshot IDs.

Compressed bundle at current snapshot: 896,648 bytes. HTTP endpoints passed local integration tests covering validation, filtering, profile lookup and snapshot coherence; scoring and scenario ranks matched NumPy for four distinct weight configurations. No deployment or paid service was provisioned.
