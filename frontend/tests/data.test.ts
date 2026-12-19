import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {rankBundle,validateBundle,unpack} from "../lib/data.ts";
import type {Bundle} from "../lib/types.ts";
const b=validateBundle(JSON.parse(gunzipSync(readFileSync(new URL("../../data/published/bundle.json.gz",import.meta.url))).toString()) as Bundle);
test("full portable publication validates",()=>{assert.equal(unpack(b).length,b.quality.rows);assert.equal(b.snapshot_id,b.clusters.snapshot_id)});
test("default and custom weights rank consistently",()=>{const ranks=rankBundle(b,b.ranking.defaults);assert.equal(ranks.length,b.ranking.agreement.v2_candidates);if(b.snapshot_id.startsWith("2bcff9")){assert.equal(ranks[0].name,"Kepler-1649 c");assert.ok(Math.abs(ranks[0].score-84.56659267480578)<1e-10);assert.equal(ranks[0].best_rank,1);assert.equal(ranks[0].worst_rank,5);assert.equal(rankBundle(b,[1,0,0,0])[0].name,"Proxima Cen b")}assert.throws(()=>rankBundle(b,[0,0,0,0]))});
