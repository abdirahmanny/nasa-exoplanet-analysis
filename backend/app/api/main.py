"""Read-only FastAPI service. No database credentials, network or model training."""
from typing import Literal, Annotated
import math

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from .bundle import BUNDLE_PATH, filter_catalog, load, rank_features, score_feature, normalized

app=FastAPI(title="Atlas",version="2.0",description="Snapshot-backed NASA exoplanet analytics; scores are exploratory, not habitability probabilities.")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["GET"],allow_headers=["*"],allow_credentials=False)

def catalog():
    try: return load()
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503,"Validated catalog unavailable") from exc

@app.get("/health")
def health():
    b,_,_,_=catalog()
    return {"status":"ok","snapshot_id":b["snapshot_id"],"rows":b["quality"]["rows"]}

@app.get("/v1/bundle")
def bundle():
    catalog()
    return FileResponse(BUNDLE_PATH,media_type="application/gzip",headers={"Cache-Control":"public, max-age=300"})

@app.get("/v1/quality")
def quality():
    b,_,_,_=catalog()
    return {k:b[k] for k in ("snapshot_id","fetched_at","source","query","quality","runs")}

@app.get("/v1/clusters")
def clusters():
    return catalog()[0]["clusters"]

@app.get("/v1/catalog")
def planets(q:Annotated[str,Query(max_length=200)]="",candidate_only:bool=False,
            min_radius:Annotated[float|None,Query(ge=0)]=None,max_radius:Annotated[float|None,Query(ge=0)]=None,
            min_flux:Annotated[float|None,Query(ge=0)]=None,max_flux:Annotated[float|None,Query(ge=0)]=None,
            sort:Literal["pl_name","pl_rade","pl_insol","pl_bmasse","pl_eqt","sy_dist","disc_year"]="pl_name",
            descending:bool=False,limit:Annotated[int,Query(ge=1,le=100)]=25,offset:Annotated[int,Query(ge=0)]=0):
    for lo,hi in ((min_radius,max_radius),(min_flux,max_flux)):
        if any(v is not None and not math.isfinite(v) for v in (lo,hi)) or (lo is not None and hi is not None and lo>hi):
            raise HTTPException(422,"Invalid bounds")
    b,rows,_,features=catalog()
    found=filter_catalog(rows,features,search=q,candidate_only=candidate_only,min_radius=min_radius,
                         max_radius=max_radius,min_flux=min_flux,max_flux=max_flux,sort=sort,descending=descending)
    return {"snapshot_id":b["snapshot_id"],"total":len(found),"offset":offset,"limit":limit,"items":found[offset:offset+limit]}

@app.get("/v1/profile")
def profile(name:Annotated[str,Query(min_length=1,max_length=200)]):
    b,_,lookup,features=catalog()
    if name not in lookup: raise HTTPException(404,"Planet not found")
    return {"snapshot_id":b["snapshot_id"],"planet":lookup[name],"features":features[name],
            "default_similarity":score_feature(features[name],b["ranking"]["defaults"])}

@app.get("/v1/rankings")
def rankings(radius:Annotated[float,Query(ge=0)]=.3,flux:Annotated[float,Query(ge=0)]=.4,
             mass:Annotated[float,Query(ge=0)]=.15,temperature:Annotated[float,Query(ge=0)]=.15):
    b,_,_,_=catalog()
    try:
        weights=normalized([radius,flux,mass,temperature])
        items=rank_features(b,weights)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    return {"snapshot_id":b["snapshot_id"],"weights":weights,"items":items}
