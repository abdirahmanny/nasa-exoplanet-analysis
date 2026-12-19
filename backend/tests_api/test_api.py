import gzip,json,time,unittest
from fastapi.testclient import TestClient
from backend.app.api.main import app
from backend.app.api.bundle import load,rank_features
from backend.app.analytics.engine import prepare_catalog,score_catalog,sensitivity,FEATURES
from backend.app.analytics.report import read_publication
from backend.app.catalog import DATA_DIR

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app)
        cls.bundle,cls.rows,_,_=load()

    def test_full_bundle_and_identity(self):
        r=self.client.get("/v1/bundle");self.assertEqual(r.status_code,200)
        b=json.loads(gzip.decompress(r.content))
        self.assertEqual(b["snapshot_id"],self.client.get("/health").json()["snapshot_id"])
        self.assertEqual(len(b["catalog"]["rows"]),b["quality"]["rows"])
        self.assertEqual(b["clusters"]["snapshot_id"],b["snapshot_id"])

    def test_pagination_filter_and_profile(self):
        a=self.client.get("/v1/catalog?limit=3").json()
        b=self.client.get("/v1/catalog?limit=3&offset=3").json()
        self.assertEqual(a["total"],len(self.rows))
        self.assertFalse({r["pl_name"] for r in a["items"]}&{r["pl_name"] for r in b["items"]})
        c=self.client.get("/v1/catalog?candidate_only=true&q=TRAPPIST").json()
        self.assertTrue(c["items"]);self.assertTrue(all("TRAPPIST" in r["pl_name"] for r in c["items"]))
        self.assertEqual(self.client.get("/v1/profile",params={"name":a["items"][0]["pl_name"]}).status_code,200)
        self.assertEqual(self.client.get("/v1/profile?name=unknown").status_code,404)
        for url in ("/v1/catalog?limit=101","/v1/catalog?sort=invalid","/v1/catalog?min_flux=5&max_flux=1",
                    "/v1/rankings?radius=0&mass=0&flux=0&temperature=0"):
            self.assertEqual(self.client.get(url).status_code,422)

    def test_numpy_and_lightweight_ranking_parity(self):
        _,frame=read_publication(DATA_DIR/"published/snapshot.json.gz")
        prepared=prepare_catalog(frame)
        for weights in ([.3,.4,.15,.15],[1,0,0,0],[.1,.2,.5,.2],[0,0,1,0]):
            w=dict(zip(FEATURES,weights))
            expected=score_catalog(prepared,w)
            expected=expected[expected.candidate_rank.notna()].set_index("pl_name")
            stability=sensitivity(prepared,w).set_index("pl_name")
            result=rank_features(self.bundle,weights)
            self.assertEqual([r["name"] for r in result],expected.index.tolist())
            for row in result:
                target=expected.loc[row["name"]]
                for k in ("score","coverage","partial_interval_min","partial_interval_max"):
                    self.assertAlmostEqual(row[k],target[k],places=10)
                for k in ("best_rank","median_rank","worst_rank"):
                    self.assertEqual(row[k],stability.loc[row["name"],k])

if __name__=="__main__": unittest.main()
