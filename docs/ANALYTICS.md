# Atlas V2 analytical engine

The engine is an exploratory multi-criteria Earth-similarity model, not a validated measure of habitability or a probability that life exists.

## Reproduce the analysis

From the repository root after installing `backend/requirements.txt`:

```bash
python -m backend.app.analytics.report
python -m backend.app.analytics.report --weights 30 40 15 15 --output reports/analysis.json
python -m backend.app.analytics.report --include-catalog --output reports/full-analysis.json
python -m unittest discover -s backend/tests -v
```

Weights are in radius, insolation, mass and temperature order. They can be relative percentages or any finite nonnegative numbers, not all zero. The engine normalizes them to sum to one. Reports are generated on demand from the selected full snapshot, so they do not become independently stale after a refresh. Each report identifies the source hash, fetched time, model version, weights and sensitivity seed. Use `--snapshot` for another compatible publication and `--scenarios` (1–1024) to change the scenario count. JSON uses null for unavailable values.

## Model

| Feature | NASA field | Earth reference | Default weight |
|---|---|---:|---:|
| Radius | pl_rade | 1 Earth radius | 0.30 |
| Insolation | pl_insol | 1 Earth flux | 0.40 |
| Mass | pl_bmasse | 1 Earth mass | 0.15 |
| Equilibrium temperature | pl_eqt | approximately 255 K | 0.15 |

NASA's [PSCompPars definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html) describe these fields and their provenance. The temperature reference is the approximate effective radiating temperature, not Earth's mean surface temperature; NASA's [Earth Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html) lists a black-body temperature of 254 K. Differences in equilibrium temperature assumptions among sources are not corrected by this heuristic.

For a valid feature x with Earth reference r, similarity is min(x/r, r/x), with zero mapped to zero. Thus half or twice the reference receives the same 0.5 similarity. Each feature has a bounded [0,1] score independent of its units; 1 is the reference. Invalid and absent values are unavailable, not zero measurements.

For normalized weights w, define weighted coverage C as the sum of weights for usable features, and the conservative score S as 100 times the sum of weighted available similarities. Unknown contributions may range from zero to their full weight: the engine reports S and its possible maximum S + 100(1-C), plus the observed-only similarity S/C for transparency. An unknown value is not evidence of dissimilarity; ranking by S is a deliberate conservative preference for well-supported candidates. When coverage is zero, the score is unavailable. Weights and individual contributions are exposed alongside raw input values.

Known radius/insolation upper or lower limit flags exclude those values from point scoring and screening. Mass includes source-tagged actual mass, corrected minimum-mass estimates and mass-radius model estimates; uncorrected minimum masses and unknown provenance are excluded from point scoring, but retained in profiles. Stage 3 does not yet collect mass limit flags or mass/temperature error columns. A modeled mass can be correlated with radius, and temperature with insolation; these are not independent scientific measurements. The default weights are a design choice, not fitted or validated against life labels. A user can set a feature's weight to zero.

A candidate retains the original inclusive radius <= 1.8 and insolation 0.35–1.5 screening criteria, provided those values are usable. The engine retains the entire catalog with per-feature scores and distinct screening/candidate flags. Only candidates with positive-weight evidence get candidate ranks; ties use descending coverage and ascending name. This radius screen is not composition proof; a flux screen cannot determine actual surface conditions.

## Partial uncertainty and stability

For radius and flux with both finite signed NASA error values, construct the interval [max(0, x + err2), x + err1]. The exact minimum similarity is the smaller endpoint similarity; the maximum is 1 if the interval crosses the Earth reference, otherwise the larger endpoint similarity. Propagate bounds through nonnegative weights. No random distribution or independent-error assumption is needed. Unknown features contribute the full possible [0,1] interval; usable features without reported error pairs are held fixed. Reported bounds are partial sensitivity bounds, **not confidence intervals**. Error-weight coverage indicates which proportion of the scoring weights has both errors. Unknown mass and temperature uncertainties and correlated systematics are not modeled.

For weight sensitivity the engine generates 128 reproducible configurations by default (seed 42). Each nonzero weight is independently multiplied by a uniform factor in [0.5,1.5] and the result renormalized. Zero weights remain zero. Each candidate gets best, median and worst rank and fraction of scenarios in the top 10. These are conditional scenario statistics, not probabilities of habitability or confidence estimates.

The V1 comparison computes the original sum of absolute radius and flux deviations on the same current snapshot (not on a different historical catalog). Score-rank Spearman correlation uses the intersection with V2, averages ties, and returns null when agreement is undefined; top-10 overlap uses the two original lists. Positive rank_change means a candidate improved in V2.

## Verified results

Snapshot SHA-256: `2bcff9fef16300ea5031a4a40a9d5b33d70b4eb1099c3f284b67c9e35733104f` (December 18, 2026).

- Full catalog: 6,488 planets; 5,839 screenable point estimates (5 fewer than Stage 3's raw non-null count because of radius limit flags).
- Both V1 and V2 produce 39 candidates on this snapshot. There are 4,963 full-default-weight coverage records, and 3,410 records have both radius and flux error pairs.
- Default V2 top three: Kepler-1649 c (84.57), TOI-700 d (83.92), and TOI-700 e (83.85). The first uses a mass-radius-model mass estimate.
- Rank correlation with V1: 0.8052; top-10 overlap: 6. In the 128 scenarios, Kepler-1649 c ranges from rank 1–5, and TOI-700 d from rank 1–3.
- 26 offline unit/regression tests and 23 real PostgreSQL/parser/integration tests pass (49 total). Full PostgreSQL vs portable-file score, coverage, candidate ranks and uncertainty bounds match across every record. Verified using Python 3.12, Pandas 2.2.3, NumPy 2.3.5 and a temporary PostgreSQL 16.2 instance; Docker startup was not tested in this environment.

The analytics CLI requires no database or paid service. `read_analytics_catalog` supplies the same frame fields from PostgreSQL; Stage 6 can reuse both data sources. The live V1 interface has not been changed and the new analytics are not yet exposed in a browser.
