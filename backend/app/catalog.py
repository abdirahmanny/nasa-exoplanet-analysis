"""Load a V1 snapshot and run the shared analytical pipeline."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .analytics.insolation import compare_insolation, summarize_insolation, InsolationSummary
from .analytics.similarity import rank_candidates
from .preprocessing.screening import clean_planets, screen_rocky, screen_insolation

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
REQUIRED_COLUMNS = ("pl_name", "pl_rade", "pl_insol", "pl_orbsmax", "st_lum")


@dataclass
class CatalogAnalysis:
    raw: pd.DataFrame
    clean: pd.DataFrame
    rocky: pd.DataFrame
    ranked: pd.DataFrame
    energy: pd.DataFrame
    insolation: InsolationSummary


def load_catalog(path: Path = DATA_DIR / "exoplanets.csv") -> pd.DataFrame:
    """Read the checked-in snapshot; never perform network calls here."""
    planets = pd.read_csv(path)
    missing = set(REQUIRED_COLUMNS) - set(planets.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    return planets


def analyze_catalog(planets: pd.DataFrame) -> CatalogAnalysis:
    """Compute every V1 result from the same input snapshot."""
    clean = clean_planets(planets)
    rocky = screen_rocky(clean)
    ranked = rank_candidates(screen_insolation(rocky))
    energy = compare_insolation(clean)
    return CatalogAnalysis(
        planets.copy(), clean, rocky, ranked, energy, summarize_insolation(energy)
    )
