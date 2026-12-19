# API

The read-only FastAPI service uses the published gzip bundle, without a runtime database connection or model training.

| Endpoint | Description |
| --- | --- |
| GET /health | Catalog status |
| GET /v1/catalog | Search, numeric filters, sorting and pagination |
| GET /v1/profile?name=… | Planet properties and score components |
| GET /v1/rankings | Candidate rankings with configurable weights |
| GET /v1/clusters | PCA, cluster profiles and model evaluations |
| GET /v1/quality | Snapshot metadata and refresh history |
| GET /v1/bundle | Compressed full-data bundle |

Ranking weight parameters are `radius`, `flux`, `mass` and `temperature`. Run the API locally and visit `/docs` for the OpenAPI schema and parameter definitions.
