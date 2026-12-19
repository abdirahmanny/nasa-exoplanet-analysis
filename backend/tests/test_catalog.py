"""Core regression and edge-case checks, runnable without Streamlit."""

from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from backend.app.analytics.insolation import compare_insolation, summarize_insolation
from backend.app.analytics.similarity import rank_candidates
from backend.app.catalog import DATA_DIR, analyze_catalog, load_catalog
from backend.app.preprocessing.screening import clean_planets, screen_insolation, screen_rocky


def planet(name, radius=1.0, flux=1.0, distance=1.0, luminosity=0.0):
    return dict(
        pl_name=name, pl_rade=radius, pl_insol=flux,
        pl_orbsmax=distance, st_lum=luminosity, st_teff=np.nan,
    )


class ScreeningTests(unittest.TestCase):
    def test_only_required_missing_measurements_are_removed(self):
        df = pd.DataFrame([
            planet("valid"), planet("missing radius", radius=np.nan),
            planet("missing flux", flux=np.nan),
        ])
        self.assertEqual(clean_planets(df)["pl_name"].tolist(), ["valid"])

    def test_inclusive_thresholds(self):
        df = pd.DataFrame([
            planet("radius boundary", radius=1.8),
            planet("low flux", flux=0.35),
            planet("high flux", flux=1.5),
            planet("large", radius=1.80001),
            planet("dim", flux=0.34999),
            planet("bright", flux=1.50001),
        ])
        self.assertEqual(
            screen_insolation(screen_rocky(clean_planets(df)))["pl_name"].tolist(),
            ["radius boundary", "low flux", "high flux"],
        )

    def test_score_and_order(self):
        df = pd.DataFrame([planet("Far", 1.4, 0.8), planet("Earth"), planet("Near", 1.1, 0.9)])
        before = df.copy(deep=True)
        ranked = rank_candidates(df)
        self.assertEqual(ranked["pl_name"].tolist(), ["Earth", "Near", "Far"])
        np.testing.assert_allclose(ranked["earth_similarity_score"], [0, 0.2, 0.6])
        assert_frame_equal(df, before)


class InsolationTests(unittest.TestCase):
    def test_log_luminosity_and_relative_discrepancy(self):
        df = pd.DataFrame([planet("Earth"), planet("Test", flux=2, distance=2, luminosity=1)])
        energy = compare_insolation(df)
        np.testing.assert_allclose(energy["calculated_insol"], [1, 2.5])
        np.testing.assert_allclose(energy["percent_difference"], [0, 25])
        summary = summarize_insolation(energy)
        self.assertEqual(summary.count, 2)
        self.assertAlmostEqual(summary.mean_discrepancy, 12.5)
        self.assertAlmostEqual(summary.median_discrepancy, 12.5)

    def test_invalid_denominators_and_missing_inputs(self):
        df = pd.DataFrame([
            planet("valid"), planet("zero distance", distance=0),
            planet("negative distance", distance=-1), planet("zero flux", flux=0),
            planet("negative flux", flux=-1), planet("missing distance", distance=np.nan),
            planet("missing luminosity", luminosity=np.nan), planet("missing flux", flux=np.nan),
        ])
        before = df.copy(deep=True)
        self.assertEqual(compare_insolation(df)["pl_name"].tolist(), ["valid"])
        assert_frame_equal(df, before)

    def test_empty_comparison(self):
        energy = compare_insolation(pd.DataFrame([planet("invalid", distance=0)]))
        summary = summarize_insolation(energy)
        self.assertEqual(summary.count, 0)
        self.assertIsNone(summary.mean_discrepancy)
        self.assertIsNone(summary.median_discrepancy)


class CatalogTests(unittest.TestCase):
    def test_original_catalog_regression(self):
        result = analyze_catalog(load_catalog())
        self.assertEqual((len(result.raw), len(result.clean), len(result.rocky), len(result.ranked)),
                         (6451, 5816, 1440, 39))
        expected = pd.read_csv(DATA_DIR / "ranked_exoplanets.csv")
        assert_frame_equal(result.ranked, expected, check_exact=False, rtol=1e-12, atol=1e-12)
        self.assertEqual(result.ranked.iloc[0]["pl_name"], "Teegarden's Star b")
        self.assertEqual(result.insolation.count, 5552)
        self.assertAlmostEqual(result.insolation.mean_discrepancy, 43.57457029258299)
        self.assertAlmostEqual(result.insolation.median_discrepancy, 3.9598993408477936)
        self.assertEqual(
            result.energy.loc[result.energy["percent_difference"].idxmax(), "pl_name"],
            "TOI-6478 b",
        )

    def test_empty_candidate_set(self):
        result = analyze_catalog(pd.DataFrame([planet("large", radius=9)]))
        self.assertTrue(result.ranked.empty)
        self.assertIn("earth_similarity_score", result.ranked.columns)

    def test_missing_required_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            pd.DataFrame({"pl_name": ["A"]}).to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, "pl_rade"):
                load_catalog(path)

    def test_pipeline_does_not_modify_input(self):
        df = pd.DataFrame([planet("A")])
        before = df.copy(deep=True)
        result = analyze_catalog(df)
        assert_frame_equal(df, before)
        self.assertNotIn("calculated_insol", result.clean.columns)


if __name__ == "__main__":
    unittest.main()
