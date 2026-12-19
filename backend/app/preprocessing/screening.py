"""The original Atlas V1 candidate screening rules."""

import pandas as pd

MAX_RADIUS = 1.8
MIN_INSOLATION = 0.35
MAX_INSOLATION = 1.5


def clean_planets(planets: pd.DataFrame) -> pd.DataFrame:
    """Keep records containing both measurements needed for screening."""
    return planets.dropna(subset=["pl_rade", "pl_insol"]).copy()


def screen_rocky(planets: pd.DataFrame) -> pd.DataFrame:
    """Use radius as a proxy, not proof, of rocky composition."""
    return planets.loc[planets["pl_rade"] <= MAX_RADIUS].copy()


def screen_insolation(planets: pd.DataFrame) -> pd.DataFrame:
    """Apply the inclusive V1 flux range in Earth units."""
    return planets.loc[
        planets["pl_insol"].between(MIN_INSOLATION, MAX_INSOLATION)
    ].copy()
