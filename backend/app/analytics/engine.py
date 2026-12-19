"""Explainable Earth-likeness scores, not probabilities of habitability."""

from dataclasses import dataclass
from collections.abc import Mapping
import math

import numpy as np
import pandas as pd

from ..preprocessing.screening import MAX_RADIUS, MIN_INSOLATION, MAX_INSOLATION

MODEL_VERSION = "atlas-similarity-v2.0"
FEATURES = ("radius", "insolation", "mass", "temperature")
COLUMNS = ("pl_rade", "pl_insol", "pl_bmasse", "pl_eqt")
REFERENCE = np.array([1.0, 1.0, 1.0, 255.0])
DEFAULT_WEIGHTS = dict(zip(FEATURES, (0.30, 0.40, 0.15, 0.15)))
MASS_POINT_ESTIMATES = {"Mass", "M-R relationship", "Msin(i)/sin(i)"}


def normalize_weights(weights: Mapping[str, float] | None = None) -> np.ndarray:
    values = DEFAULT_WEIGHTS if weights is None else weights
    if set(values) != set(FEATURES):
        raise ValueError(f"Specify exactly these weights: {', '.join(FEATURES)}")
    try:
        w = np.array([values[k] for k in FEATURES], dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Weights must be numeric") from exc
    if not np.isfinite(w).all() or (w < 0).any() or not (w > 0).any():
        raise ValueError("Weights must be finite, nonnegative and not all zero")
    # Avoid overflow when supplied weights are very large.
    w /= w.max()
    return w / w.sum()


def numeric(frame, key):
    if key not in frame:
        return np.full(len(frame), np.nan)
    return pd.to_numeric(frame[key], errors="raise").to_numpy(dtype=float, na_value=np.nan)


def similarity(values, reference):
    """Symmetric multiplicative similarity: doubling and halving score alike."""
    ratio = np.asarray(values, dtype=float) / reference
    result = np.full_like(ratio, np.nan)
    valid = np.isfinite(ratio) & (ratio >= 0)
    low = valid & (ratio <= 1)
    result[low] = ratio[low]
    high = valid & (ratio > 1)
    result[high] = 1 / ratio[high]
    return result


def interval_similarity(low, high, reference):
    """Exact extrema of the similarity curve over each reported interval."""
    a, b = similarity(low, reference), similarity(high, reference)
    return np.minimum(a, b), np.where((low <= reference) & (high >= reference),
                                      1.0, np.maximum(a, b))


@dataclass
class PreparedCatalog:
    frame: pd.DataFrame
    similarities: np.ndarray
    minimum: np.ndarray
    maximum: np.ndarray
    error_available: np.ndarray


def prepare_catalog(planets: pd.DataFrame) -> PreparedCatalog:
    required = {"pl_name", "pl_rade", "pl_insol"}
    if required - set(planets.columns):
        raise ValueError("Missing planet name, radius or insolation column")
    if planets.pl_name.isna().any() or not planets.pl_name.map(
        lambda name: isinstance(name, str) and bool(name.strip()) and name == name.strip()
    ).all() or planets.pl_name.duplicated().any():
        raise ValueError("Planet names must be unique nonempty strings without outer whitespace")
    frame = planets.copy().sort_values("pl_name", kind="stable").reset_index(drop=True)
    values = np.column_stack([numeric(frame, c) for c in COLUMNS])
    valid = np.isfinite(values) & (values > 0)
    valid[:, 1] = np.isfinite(values[:, 1]) & (values[:, 1] >= 0)

    # Explicit limits are not point estimates. Historical CSV has no flags.
    for i, c in enumerate(("pl_radelim", "pl_insollim")):
        flags = numeric(frame, c)
        valid[:, i] &= np.isnan(flags) | (flags == 0)
    provenance = frame.get("pl_bmassprov", pd.Series(None, index=frame.index, dtype=object))
    valid[:, 2] &= provenance.isin(MASS_POINT_ESTIMATES).to_numpy()

    usable = np.where(valid, values, np.nan)
    sims = np.column_stack([similarity(usable[:, i], ref) for i, ref in enumerate(REFERENCE)])
    # When a feature is unknown its possible similarity is [0,1]. No imputation.
    minimum = np.where(valid, sims, 0.0)
    maximum = np.where(valid, sims, 1.0)
    available = np.zeros_like(valid)
    for i, c in enumerate(COLUMNS[:2]):
        plus, minus = numeric(frame, c + "err1"), numeric(frame, c + "err2")
        with np.errstate(over="ignore", invalid="ignore"):
            low = np.maximum(0, usable[:, i] + minus)
            high = usable[:, i] + plus
        ok = (valid[:, i] & np.isfinite(plus) & np.isfinite(minus)
              & (plus >= 0) & (minus <= 0) & np.isfinite(high) & np.isfinite(low))
        lo, hi = interval_similarity(low[ok], high[ok], REFERENCE[i])
        minimum[ok, i], maximum[ok, i] = lo, hi
        available[ok, i] = True

    frame["screenable"] = valid[:, 0] & valid[:, 1]
    frame["candidate"] = (frame.screenable & (values[:, 0] <= MAX_RADIUS)
                          & (values[:, 1] >= MIN_INSOLATION)
                          & (values[:, 1] <= MAX_INSOLATION))
    return PreparedCatalog(frame, sims, minimum, maximum, available)


def score_catalog(prepared: PreparedCatalog, weights: Mapping[str, float] | None = None) -> pd.DataFrame:
    """Retain every record, with separate point, coverage and partial interval scores."""
    w = normalize_weights(weights)
    sims = prepared.similarities
    known = np.isfinite(sims)
    coverage = (known * w).sum(axis=1)
    contributions = np.where(known, sims, 0.0) * w
    lower = contributions.sum(axis=1)
    conditional = np.divide(lower, coverage, out=np.full(len(lower), np.nan), where=coverage > 0)
    result = prepared.frame.copy()
    for i, feature in enumerate(FEATURES):
        result[f"{feature}_similarity"] = sims[:, i]
        result[f"{feature}_contribution"] = np.where(known[:, i], 100 * contributions[:, i], np.nan)
        result[f"{feature}_error_available"] = prepared.error_available[:, i]

    # Conservative point score uses only supported evidence at fixed weights.
    # Unknown contributions are bounded, not asserted to be zero measurements.
    result["coverage"] = coverage
    result["observed_similarity"] = 100 * conditional
    result["score"] = np.where(coverage > 0, 100 * lower, np.nan)
    result["score_possible_max"] = np.where(coverage > 0, 100 * np.minimum(1, lower + 1 - coverage), np.nan)
    result["partial_interval_min"] = np.where(coverage > 0, 100 * (prepared.minimum @ w), np.nan)
    result["partial_interval_max"] = np.where(coverage > 0, 100 * (prepared.maximum @ w), np.nan)
    result["error_weight_coverage"] = prepared.error_available @ w
    result = result.sort_values(["score", "coverage", "pl_name"],
                                ascending=[False, False, True], na_position="last").reset_index(drop=True)
    result["candidate_rank"] = pd.Series(pd.NA, index=result.index, dtype="Int64")
    ranked = result.candidate & result.score.notna()
    result.loc[ranked, "candidate_rank"] = np.arange(1, int(ranked.sum()) + 1)
    return result


def sensitivity(prepared: PreparedCatalog, weights=None, *, scenarios=128, seed=42,
                variation=0.5, top_k=10) -> pd.DataFrame:
    """Perturb each positive weight by a bounded factor, then renormalize.

    Rank frequency is a scenario statistic, not a calibrated probability.
    """
    if (not isinstance(scenarios, int) or not 1 <= scenarios <= 1024
            or not isinstance(top_k, int) or not 1 <= top_k <= 100
            or not math.isfinite(variation) or not 0 <= variation < 1):
        raise ValueError("Invalid sensitivity parameters")
    w = normalize_weights(weights)
    eligible = prepared.frame.candidate.to_numpy()
    sims = prepared.similarities[eligible]
    names = prepared.frame.loc[eligible, "pl_name"].to_numpy()
    columns = ["pl_name", "best_rank", "median_rank", "worst_rank", "top_k_fraction"]
    if not len(names):
        return pd.DataFrame(columns=columns)
    known = np.isfinite(sims)
    rng = np.random.default_rng(seed)
    ws = w * rng.uniform(1 - variation, 1 + variation, size=(scenarios, len(w)))
    ws /= ws.sum(axis=1, keepdims=True)
    # Use the same summation order as the point-score engine for reproducible ties.
    scores = (np.nan_to_num(sims, nan=0.0)[:, None, :] * ws[None, :, :]).sum(axis=2)
    coverage = (known[:, None, :] * ws[None, :, :]).sum(axis=2)
    ranks = np.full(scores.shape, np.nan)
    for j in range(scenarios):
        order = np.lexsort((names, -coverage[:, j], -scores[:, j]))
        order = order[coverage[order, j] > 0]
        ranks[order, j] = np.arange(1, len(order) + 1)
    # Candidates with no positive-weight evidence remain unranked in every scenario.
    ranked = np.isfinite(ranks).any(axis=1)
    ranks = ranks[ranked]
    return pd.DataFrame({
        "pl_name": names[ranked],
        "best_rank": np.min(ranks, axis=1).astype(int),
        "median_rank": np.median(ranks, axis=1),
        "worst_rank": np.max(ranks, axis=1).astype(int),
        "top_k_fraction": np.mean(ranks <= top_k, axis=1),
    }, columns=columns).sort_values(["median_rank", "pl_name"]).reset_index(drop=True)


def compare_v1(scored: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Compare on identical eligible candidate names; lower V1 distance is better."""
    radius, flux = numeric(scored, "pl_rade"), numeric(scored, "pl_insol")
    v1 = scored.loc[np.isfinite(radius) & np.isfinite(flux)
                    & (radius <= MAX_RADIUS) & (flux >= MIN_INSOLATION)
                    & (flux <= MAX_INSOLATION), ["pl_name", "pl_rade", "pl_insol"]].copy()
    v1["v1_distance"] = (v1.pl_rade - 1).abs() + (v1.pl_insol - 1).abs()
    v1 = v1.sort_values(["v1_distance", "pl_name"]).reset_index(drop=True)
    v1["v1_rank"] = np.arange(1, len(v1) + 1)
    v2 = scored.loc[scored.candidate_rank.notna(), ["pl_name", "candidate_rank", "score"]]
    common = v1.merge(v2, on="pl_name", how="inner").sort_values("candidate_rank")
    common["rank_change"] = common.v1_rank - common.candidate_rank
    # Re-rank within intersection before calculating agreement. Average score ties.
    rho = None
    if len(common) > 1:
        a, b = common.v1_distance.rank(), common.score.rank(ascending=False)
        if a.nunique() > 1 and b.nunique() > 1:
            rho = float(a.corr(b))
    summary = {"v1_candidates": len(v1), "v2_candidates": len(v2), "common_candidates": len(common),
               "spearman_score_rank_correlation": rho,
               "top10_overlap": len(set(v1.head(10).pl_name) & set(v2.head(10).pl_name))}
    return common.reset_index(drop=True), summary
