"""Earth-distance ranking used by V1."""

import pandas as pd


def rank_candidates(candidates: pd.DataFrame) -> pd.DataFrame:
    """Rank by the sum of absolute radius and flux deviations from Earth.

    Lower is closer in these two measurements, not more likely to host life.
    The input frame is left unchanged.
    """
    ranked = candidates.copy()
    ranked["earth_similarity_score"] = (
        (ranked["pl_rade"] - 1).abs() + (ranked["pl_insol"] - 1).abs()
    )
    return ranked.sort_values("earth_similarity_score").reset_index(drop=True)
