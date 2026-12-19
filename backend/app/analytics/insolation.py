"""Compare archive flux with a luminosity-based estimate."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class InsolationSummary:
    count: int
    mean_discrepancy: float | None
    median_discrepancy: float | None


def compare_insolation(clean_planets: pd.DataFrame) -> pd.DataFrame:
    """Retain V1's comparison cohort and exclude non-positive denominators.

    The archive's luminosity is log10(L/L_sun); orbital distance is in AU.
    This is a consistency check, not a validation of the archive's accuracy.
    """
    eligible = clean_planets.dropna(
        subset=["st_lum", "pl_orbsmax", "pl_insol"]
    )
    energy = eligible.loc[
        (eligible["pl_orbsmax"] > 0) & (eligible["pl_insol"] > 0)
    ].copy()
    energy["calculated_insol"] = (
        np.power(10.0, energy["st_lum"]) / np.square(energy["pl_orbsmax"])
    )
    energy["percent_difference"] = (
        np.abs(energy["calculated_insol"] - energy["pl_insol"])
        / energy["pl_insol"] * 100
    )
    return energy


def summarize_insolation(energy: pd.DataFrame) -> InsolationSummary:
    if energy.empty:
        return InsolationSummary(0, None, None)
    differences = energy["percent_difference"]
    return InsolationSummary(
        len(energy), float(np.mean(differences)), float(np.median(differences))
    )
