import gzip
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from backend.app.analytics.engine import (
    DEFAULT_WEIGHTS, FEATURES, compare_v1, interval_similarity, normalize_weights,
    prepare_catalog, score_catalog, sensitivity, similarity,
)
from backend.app.analytics.report import build_report, read_publication
from backend.app.catalog import DATA_DIR


def planet(name="Example b", **overrides):
    row = dict(pl_name=name, pl_rade=1.0, pl_insol=1.0, pl_bmasse=1.0,
               pl_bmassprov="Mass", pl_eqt=255.0, pl_radelim=0, pl_insollim=0,
               pl_radeerr1=0.1, pl_radeerr2=-0.1, pl_insolerr1=0.2, pl_insolerr2=-0.2)
    row.update(overrides)
    return row


def score(*rows, weights=None):
    return score_catalog(prepare_catalog(pd.DataFrame(rows)), weights).set_index("pl_name")


class EngineTests(unittest.TestCase):
    def test_earth_and_symmetric_similarity(self):
        np.testing.assert_allclose(similarity(np.array([0, .5, 1, 2, 10]), 1), [0, .5, 1, .5, .1])
        row = score(planet()).iloc[0]
        self.assertAlmostEqual(row.score, 100)
        self.assertAlmostEqual(row.coverage, 1)
        self.assertAlmostEqual(row.observed_similarity, 100)

    def test_weights_validated_and_normalized(self):
        np.testing.assert_allclose(normalize_weights(dict(zip(FEATURES, [3, 4, 1.5, 1.5]))),
                                   list(DEFAULT_WEIGHTS.values()))
        np.testing.assert_allclose(normalize_weights(dict.fromkeys(FEATURES, 1e308)), [.25]*4)
        for bad in ({}, dict.fromkeys(FEATURES, 0), dict.fromkeys(FEATURES, -1),
                    dict.fromkeys(FEATURES, np.nan), dict.fromkeys(FEATURES, np.inf),
                    {**DEFAULT_WEIGHTS, "fake": 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                normalize_weights(bad)

    def test_weight_change_affects_ranking(self):
        a, b = planet("A", pl_rade=1.5), planet("B", pl_insol=1.5)
        radius = dict(zip(FEATURES, [1, 0, 0, 0]))
        flux = dict(zip(FEATURES, [0, 1, 0, 0]))
        self.assertEqual(score(a, b, weights=radius).index[0], "B")
        self.assertEqual(score(a, b, weights=flux).index[0], "A")

    def test_missing_values_not_imputed_or_renormalized_for_rank(self):
        row = score(planet(pl_bmasse=None, pl_eqt=None)).iloc[0]
        self.assertAlmostEqual(row.coverage, .7)
        self.assertAlmostEqual(row.score, 70)
        self.assertAlmostEqual(row.observed_similarity, 100)
        self.assertAlmostEqual(row.score_possible_max, 100)
        self.assertTrue(np.isnan(row.mass_contribution))
        self.assertTrue(np.isnan(row.temperature_similarity))

    def test_mass_provenance(self):
        rows = score(planet("minimum", pl_bmassprov="Msini"),
                     planet("inferred", pl_bmassprov="M-R relationship"),
                     planet("unknown", pl_bmassprov=None))
        self.assertTrue(np.isnan(rows.loc["minimum", "mass_similarity"]))
        self.assertEqual(rows.loc["inferred", "mass_similarity"], 1)
        self.assertTrue(np.isnan(rows.loc["unknown", "mass_similarity"]))

    def test_screening_boundaries_limits_and_zero_flux(self):
        rows = score(planet("lower", pl_rade=1.8, pl_insol=.35),
                     planet("upper", pl_insol=1.5), planet("outside", pl_insol=1.50001),
                     planet("bound", pl_radelim=-1), planet("zero", pl_insol=0),
                     planet("bad_radius", pl_rade=-1), planet("missing", pl_insol=None))
        self.assertTrue(rows.loc["lower", "candidate"])
        self.assertTrue(rows.loc["upper", "candidate"])
        self.assertFalse(rows.loc["outside", "candidate"])
        self.assertFalse(rows.loc["bound", "screenable"])
        self.assertFalse(rows.loc["bad_radius", "screenable"])
        self.assertFalse(rows.loc["missing", "screenable"])
        self.assertEqual(rows.loc["zero", "insolation_similarity"], 0)
        self.assertFalse(rows.loc["zero", "candidate"])

    def test_partial_interval_exact_endpoints_and_crossing(self):
        lo, hi = interval_similarity(np.array([.8, 2, 0]), np.array([1.5, 4, .5]), 1)
        np.testing.assert_allclose(lo, [2/3, .25, 0])
        np.testing.assert_allclose(hi, [1, .5, .5])
        row = score(planet()).iloc[0]
        self.assertAlmostEqual(row.partial_interval_min, 100 * (.3*.9 + .4*.8 + .15 + .15))
        self.assertAlmostEqual(row.partial_interval_max, 100)
        self.assertAlmostEqual(row.error_weight_coverage, .7)

    def test_invalid_or_one_sided_errors_unavailable(self):
        row = score(planet(pl_radeerr1=-.1, pl_insolerr2=None)).iloc[0]
        self.assertFalse(row.radius_error_available)
        self.assertFalse(row.insolation_error_available)
        self.assertEqual(row.error_weight_coverage, 0)

    def test_all_missing_active_weights_no_rank(self):
        weights = dict(zip(FEATURES, [0, 0, 1, 0]))
        prepared = prepare_catalog(pd.DataFrame([planet(pl_bmasse=None)]))
        row = score_catalog(prepared, weights).iloc[0]
        self.assertTrue(np.isnan(row.score))
        self.assertTrue(pd.isna(row.candidate_rank))
        self.assertTrue(sensitivity(prepared, weights).empty)

    def test_deterministic_ties_and_no_input_mutation(self):
        raw = pd.DataFrame([planet("Z"), planet("A")])
        before = raw.copy(deep=True)
        result = score_catalog(prepare_catalog(raw))
        self.assertEqual(list(result.pl_name), ["A", "Z"])
        self.assertEqual(list(result.candidate_rank), [1, 2])
        pd.testing.assert_frame_equal(raw, before)

    def test_sensitivity_reproducible_and_no_variation(self):
        prepared = prepare_catalog(pd.DataFrame([planet("A"), planet("B", pl_rade=1.5)]))
        a, b = sensitivity(prepared, seed=7), sensitivity(prepared, seed=7)
        pd.testing.assert_frame_equal(a, b)
        stable = sensitivity(prepared, variation=0, top_k=1).set_index("pl_name")
        self.assertEqual(stable.loc["A", "best_rank"], 1)
        self.assertEqual(stable.loc["A", "worst_rank"], 1)
        self.assertEqual(stable.loc["B", "top_k_fraction"], 0)
        for bad in (0, 1025):
            with self.assertRaises(ValueError):
                sensitivity(prepared, scenarios=bad)

    def test_v1_comparison_and_empty_candidate_set(self):
        ranked = score_catalog(prepare_catalog(pd.DataFrame([planet("A"), planet("B", pl_rade=1.5)])))
        comparison, stats = compare_v1(ranked)
        self.assertEqual(stats["common_candidates"], 2)
        self.assertAlmostEqual(stats["spearman_score_rank_correlation"], 1)
        self.assertEqual(list(comparison.rank_change), [0, 0])
        prepared = prepare_catalog(pd.DataFrame([planet(pl_insol=20)]))
        self.assertTrue(sensitivity(prepared).empty)
        self.assertEqual(compare_v1(score_catalog(prepared))[1]["common_candidates"], 0)

    def test_empty_catalog_and_duplicate_names(self):
        raw = pd.DataFrame(columns=["pl_name", "pl_rade", "pl_insol"])
        self.assertTrue(score_catalog(prepare_catalog(raw)).empty)
        with self.assertRaises(ValueError):
            prepare_catalog(pd.DataFrame([planet(), planet()]))

    def test_historical_csv_missing_optional_features(self):
        raw = pd.read_csv(DATA_DIR / "exoplanets.csv")
        ranked = score_catalog(prepare_catalog(raw))
        self.assertEqual(len(ranked), 6451)
        self.assertEqual(int(ranked.candidate.sum()), 39)
        self.assertTrue(ranked.mass_similarity.isna().all())


class PublicationTests(unittest.TestCase):
    def test_complete_snapshot_regression_and_json(self):
        envelope, raw = read_publication(DATA_DIR / "published/snapshot.json.gz")
        report = build_report(envelope, raw, include_catalog=True)
        self.assertEqual(len(report["catalog"]), envelope["quality"]["rows"])
        self.assertEqual(report["summary"]["ranked_candidates"], len(report["candidates"]))
        self.assertEqual(report["snapshot_id"], envelope["snapshot_id"])
        self.assertTrue(all(0 <= row["score"] <= 100 + 1e-10 for row in report["candidates"]))
        self.assertTrue(all(row["best_rank"] <= row["median_rank"] <= row["worst_rank"]
                            for row in report["candidates"]))
        self.assertEqual(len({row["pl_name"] for row in report["catalog"]}), len(raw))
        json.dumps(report, allow_nan=False)
        if envelope["snapshot_id"] == "2bcff9fef16300ea5031a4a40a9d5b33d70b4eb1099c3f284b67c9e35733104f":
            self.assertEqual(report["summary"]["catalog_rows"], 6488)
            self.assertEqual(report["summary"]["ranked_candidates"], 39)
            self.assertEqual(report["candidates"][0]["pl_name"], "Kepler-1649 c")

    def test_tampered_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot.json.gz"
            envelope, _ = read_publication(DATA_DIR / "published/snapshot.json.gz")
            envelope["catalog_csv"] += "x"
            with gzip.open(path, "wt", encoding="utf-8") as file:
                json.dump(envelope, file)
            with self.assertRaisesRegex(ValueError, "checksum"):
                read_publication(path)


if __name__ == "__main__":
    unittest.main()
