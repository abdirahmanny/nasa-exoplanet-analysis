# Methodology

## Data

Atlas uses NASA's [Planetary Systems Composite Parameters table](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html) through its [TAP service](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html). Composite measurements can originate from different publications. Missing values are retained as null; known radius and flux limits are excluded from point scoring.

The ingestion pipeline validates schema, ranges, unique planet names and catalog counts, then writes a content-addressed snapshot in a PostgreSQL transaction. Repeated imports are idempotent. The published bundle contains the source hash, fetch time, quality statistics, features, clustering results and recent refresh history. Failed refreshes preserve the previous catalog.

## Candidate screening and ranking

The screening thresholds are radius ≤ 1.8 Earth radii and insolation between 0.35 and 1.5 Earth flux, inclusive. Neither threshold establishes rocky composition or surface liquid water.

| Feature | Earth reference | Default weight |
| --- | ---: | ---: |
| Radius | 1 R⊕ | 0.30 |
| Insolation | 1 S⊕ | 0.40 |
| Mass | 1 M⊕ | 0.15 |
| Equilibrium temperature | 255 K | 0.15 |

For a measured value x and reference r, feature similarity is min(x/r, r/x), or zero for a measured zero. Weights are normalized to sum to one. The score is 100 × the weighted sum of available similarities; coverage is the sum of weights with usable measurements. Unavailable features reduce coverage, and their possible contribution is included in the upper bound. Uncorrected minimum masses and unknown mass provenance are excluded from point scoring.

Radius and flux error intervals produce partial score bounds. Features without error pairs are held fixed, except for unavailable measurements, which contribute their full possible range. These are not confidence intervals. Weight sensitivity uses 128 seeded scenarios, scaling each nonzero weight by a factor between 0.5 and 1.5 before renormalizing.

The [Earth temperature reference](https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html) approximates effective radiating temperature, not surface temperature. The weights and thresholds are heuristics, and correlated measurements, atmospheric properties and selection bias limit the interpretation.

The two-feature baseline ranks candidates by absolute radius and flux deviations from Earth. Atlas compares that baseline with the four-feature score on the same snapshot.

The Statistics tab also compares archived flux with the estimate 10^st_lum / pl_orbsmax², using planets with a recorded radius, positive flux and orbital distance, and a recorded stellar luminosity. Mean and median absolute relative differences are consistency diagnostics, not error estimates for NASA measurements.

## Clustering

Positive point estimates for radius, insolation, orbital period and stellar effective temperature are log-transformed and standardized. Records with unusable values are excluded only from clustering, not the catalog.

K-means (k=2–6) and DBSCAN are evaluated using silhouette score, assignment coverage and minimum cluster size. Selection requires at least 80% assigned and a smallest cluster of at least 1% of eligible records. Five seeded 80% subsample refits measure adjusted Rand agreement. PCA provides a two-dimensional visualization of the transformed features.

In the December 2026 snapshot, 5,775 planets were eligible. K-means with k=2 achieved a sampled silhouette of 0.418 and mean subsample ARI of 0.993. DBSCAN did not meet the selection criteria. The first two principal components explained 82.46% of variance.

Clustering describes similarity rather than habitability. The models have no labels indicating whether a planet supports life.
