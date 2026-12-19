import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { fileURLToPath } from "node:url";
const at = (path) => fileURLToPath(new URL(path, import.meta.url));
const dir="../../data/published/";
const read=(name)=>JSON.parse(gunzipSync(readFileSync(at(dir+name)),{maxOutputLength:32*1024*1024}));
const b=read("bundle.json.gz"),s=read("snapshot.json.gz"),c=read("clusters.json.gz");
if(b.schema_version!==1||b.snapshot_id!==s.snapshot_id||b.snapshot_id!==c.snapshot_id||b.clusters.snapshot_id!==b.snapshot_id||
   b.catalog.rows.length!==s.quality.rows||b.features.length!==s.quality.rows||c.points.length!==c.eligible_rows)throw new Error("Build blocked: inconsistent publication. Run the full refresh/export pipeline.");
mkdirSync(at("../public/"), { recursive:true });
copyFileSync(at(dir+"bundle.json.gz"), at("../public/atlas-bundle.json.gz"));
