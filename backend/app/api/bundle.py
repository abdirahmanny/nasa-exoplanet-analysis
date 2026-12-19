"""Read-only serving logic using only stdlib and batch-computed features."""
import gzip
import json
import math
from pathlib import Path
from functools import lru_cache
from statistics import median

ROOT=Path(__file__).resolve().parents[3]
BUNDLE_PATH=ROOT/"data/published/bundle.json.gz"


@lru_cache(maxsize=2)
def _load(path, mtime, size):
    with gzip.open(path,"rb") as f:
        raw=f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:
        raise ValueError("Bundle exceeds limit")
    b=json.loads(raw)
    if b.get("schema_version")!=1 or b["snapshot_id"]!=b["clusters"]["snapshot_id"]:
        raise ValueError("Bundle schema or snapshot mismatch")
    rows=[dict(zip(b["catalog"]["columns"],r,strict=True)) for r in b["catalog"]["rows"]]
    names=[r["pl_name"] for r in rows]
    if (len(rows)!=b["quality"]["rows"] or len(set(names))!=len(names)
            or names!=[f["name"] for f in b["features"]]):
        raise ValueError("Bundle catalog mismatch")
    return b, rows, dict(zip(names,rows)), {f["name"]:f for f in b["features"]}


def load(path=BUNDLE_PATH):
    stat=path.stat()
    return _load(str(path),stat.st_mtime_ns,stat.st_size)


def normalized(weights):
    if len(weights)!=4 or any(not math.isfinite(w) or w<0 for w in weights) or max(weights)<=0:
        raise ValueError("Four finite nonnegative weights, not all zero, required")
    scaled=[v/max(weights) for v in weights]
    return [v/sum(scaled) for v in scaled]


def score_feature(f,w):
    s=f["s"]; coverage=sum(wi for wi,si in zip(w,s) if si is not None)
    if coverage<=0: return None
    contributions=[100*wi*si if si is not None else None for wi,si in zip(w,s)]
    score=100*sum(wi*si for wi,si in zip(w,s) if si is not None)
    return {"name":f["name"],"score":score,"coverage":coverage,
            "observed_similarity":score/coverage,"score_possible_max":min(100,score+100*(1-coverage)),
            "partial_interval_min":100*sum(a*b for a,b in zip(w,f["lo"])),
            "partial_interval_max":100*sum(a*b for a,b in zip(w,f["hi"])),
            "error_weight_coverage":sum(wi for wi,err in zip(w,f["errors"]) if err),
            "contributions":contributions,"similarities":s}


def rank_features(bundle, weights):
    w=normalized(weights)
    candidates=[f for f in bundle["features"] if f["candidate"]]
    def ranked(w):
        rows=[s for f in candidates if (s:=score_feature(f,w)) is not None]
        return sorted(rows,key=lambda r:(-r["score"],-r["coverage"],r["name"]))
    base=ranked(w)
    ranks={r["name"]:[] for r in base}
    for factors in bundle["ranking"]["scenario_factors"]:
        alternative=normalized([a*b for a,b in zip(w,factors)])
        for i,r in enumerate(ranked(alternative),1):
            if r["name"] in ranks: ranks[r["name"]].append(i)
    v1={r["pl_name"]:r["v1_rank"] for r in bundle["ranking"]["v1_comparison"]}
    for i,r in enumerate(base,1):
        history=ranks[r["name"]]
        r.update(rank=i,v1_rank=v1.get(r["name"]),best_rank=min(history),
                 median_rank=median(history),worst_rank=max(history),
                 top10_fraction=sum(x<=10 for x in history)/len(history))
    return base


def filter_catalog(rows, features, *, search="", candidate_only=False, min_radius=None,
                   max_radius=None, min_flux=None, max_flux=None, sort="pl_name", descending=False):
    key=search.casefold()
    def within(value,low,high):
        return (low is None and high is None) or (value is not None and
            (low is None or value>=low) and (high is None or value<=high))
    selected=[r for r in rows if (key in r["pl_name"].casefold() or key in (r["hostname"] or "").casefold())
        and (not candidate_only or features[r["pl_name"]]["candidate"])
        and within(r["pl_rade"],min_radius,max_radius) and within(r["pl_insol"],min_flux,max_flux)]
    known=[r for r in selected if r[sort] is not None]
    unknown=[r for r in selected if r[sort] is None]
    known.sort(key=lambda r:r["pl_name"])
    known.sort(key=lambda r:r[sort],reverse=descending)
    return known+sorted(unknown,key=lambda r:r["pl_name"])
