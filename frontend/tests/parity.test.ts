import test from "node:test";
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {readFileSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {rankBundle,validateBundle,unpack,insolationSummary} from "../lib/data.ts";
import type {Bundle,Rank} from "../lib/types.ts";
const file=new URL("../../data/published/bundle.json.gz",import.meta.url);
const b=validateBundle(JSON.parse(gunzipSync(readFileSync(file)).toString()) as Bundle);
test("TypeScript browser fallback equals Python API for all candidate ranks and intervals",()=>{
 const configurations=[[.3,.4,.15,.15],[1,0,0,0],[.1,.2,.5,.2],[0,0,1,0]];
 const data=JSON.parse(execFileSync(process.env.ATLAS_PYTHON??"python",["-c",
  "import json; from backend.app.api.bundle import load,rank_features; b=load()[0]; print(json.dumps([rank_features(b,w) for w in "+JSON.stringify(configurations)+"]))"],{cwd:new URL("../../",import.meta.url),encoding:"utf8"})) as Rank[][];
 configurations.forEach((config,i)=>{
  const actual=rankBundle(b,config),expected=data[i];
  assert.deepEqual(actual.map(r=>r.name),expected.map(r=>r.name));
  actual.forEach((r,j)=>{const e=expected[j];for(const k of ["score","coverage","observed_similarity","partial_interval_min","partial_interval_max","score_possible_max","error_weight_coverage","top10_fraction"] as const)assert.ok(Math.abs(r[k]-e[k])<1e-9,k);for(const k of ["rank","v1_rank","best_rank","median_rank","worst_rank"] as const)assert.equal(r[k],e[k],k)})
 })
});

test("Browser flux consistency agrees with the Python analysis",()=>{
 const expected=JSON.parse(execFileSync(process.env.ATLAS_PYTHON??"python",["-c",
  "import json; from dataclasses import asdict; from backend.app.analytics.report import read_publication; from backend.app.analytics.insolation import compare_insolation,summarize_insolation; from backend.app.preprocessing.screening import clean_planets; from backend.app.catalog import DATA_DIR; _,df=read_publication(DATA_DIR/'published/snapshot.json.gz'); print(json.dumps(asdict(summarize_insolation(compare_insolation(clean_planets(df))))))"],{cwd:new URL("../../",import.meta.url),encoding:"utf8"}));
 const actual=insolationSummary(unpack(b));
 assert.equal(actual.count,expected.count);
 assert.ok(Math.abs(actual.mean!-expected.mean_discrepancy)<1e-8);
 assert.ok(Math.abs(actual.median!-expected.median_discrepancy)<1e-8);
});
