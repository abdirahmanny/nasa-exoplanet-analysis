import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from backend.app.analytics.report import read_publication
from backend.app.catalog import DATA_DIR
from backend.app.ml.publication import load_clusters
from backend.app.ml.train import feature_frame, publish, train

class MLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope, cls.frame = read_publication(DATA_DIR / "published/snapshot.json.gz")

    def test_real_catalog_artifact_and_coverage(self):
        r = load_clusters(DATA_DIR / "published/clusters.json.gz", self.envelope["snapshot_id"])
        self.assertEqual(r["catalog_rows"], len(self.frame))
        self.assertEqual(r["eligible_rows"] + r["excluded_rows"], len(self.frame))
        self.assertEqual(sum(p["count"] for p in r["models"]["kmeans"]["profiles"]), r["eligible_rows"])
        self.assertTrue(0 <= sum(r["pca"]["explained_variance_ratio"]) <= 1)
        self.assertTrue(any(t["algorithm"] == "dbscan" for t in r["trials"]))

    def test_invalid_features_excluded_not_imputed(self):
        frame = pd.DataFrame({"pl_name":["a","b","c","d"], "pl_rade":[1,2,None,1],
            "pl_insol":[1,0,1,1],"pl_orbper":[5,10,15,7],"st_teff":[4000,5000,5000,6000],
            "pl_radelim":[0,0,0,-1]})
        eligible, values, missing = feature_frame(frame)
        self.assertEqual(eligible.pl_name.tolist(), ["a"])
        self.assertEqual(missing["pl_rade"], 2)
        self.assertEqual(missing["pl_insol"], 1)

    def test_seeded_training_reproducible_and_input_order_independent(self):
        rng=np.random.default_rng(10)
        a=np.exp(rng.normal(0,.12,(40,4))); b=np.exp(rng.normal(3,.12,(40,4)))
        frame=pd.DataFrame(np.r_[a,b],columns=["pl_rade","pl_insol","pl_orbper","st_teff"])
        frame["pl_name"]=[f"p{i:03}" for i in range(len(frame))]
        first=train(frame,"hash"); second=train(frame.sample(frac=1,random_state=9),"hash")
        for report in (first,second): report.pop("training_seconds")
        self.assertEqual(first,second)
        self.assertGreater(first["models"]["kmeans"]["trial"]["silhouette"], .8)

    def test_mismatched_artifact_rejected(self):
        r=load_clusters(DATA_DIR/"published/clusters.json.gz",self.envelope["snapshot_id"])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"artifact.gz"; publish(p,r)
            with self.assertRaisesRegex(ValueError,"snapshot mismatch"): load_clusters(p,"wrong")
            bad=copy.deepcopy(r); bad["models"]["kmeans"]["labels"].pop(); publish(p,bad)
            with self.assertRaisesRegex(ValueError,"label count"): load_clusters(p,r["snapshot_id"])

if __name__ == "__main__":
    unittest.main()
