import type {Bundle, Feature, Planet, Rank, Scalar} from "./types.ts";
export function validateBundle(b: Bundle): Bundle {
  if(b.schema_version!==1 || b.snapshot_id!==b.clusters.snapshot_id || b.catalog.rows.length!==b.quality.rows || b.features.length!==b.quality.rows) throw new Error("Catalog publication is inconsistent");
  const nameIndex=b.catalog.columns.indexOf("pl_name");
  if(nameIndex<0 || b.catalog.rows.some((row,i)=>row.length!==b.catalog.columns.length || row[nameIndex]!==b.features[i].name) || new Set(b.features.map(f=>f.name)).size!==b.features.length) throw new Error("Catalog identifiers do not match");
  if(Object.values(b.clusters.models).some(m=>m.labels.length!==b.clusters.points.length)) throw new Error("Cluster labels do not match");
  return b;
}
export function unpack(b:Bundle):Planet[]{return b.catalog.rows.map(row=>Object.fromEntries(b.catalog.columns.map((k,i)=>[k,row[i]])) as Planet)}
export async function fetchBundle(signal?:AbortSignal):Promise<{bundle:Bundle;mode:"api"|"snapshot"}>{
  const remote=process.env.NEXT_PUBLIC_ATLAS_API_URL?.replace(/\/$/,"");
  const read=async(url:string,extra?:AbortSignal)=>{
    const response=await fetch(url,{signal:extra??signal,cache:"default"});
    if(!response.ok || !response.body)throw new Error("Publication unavailable");
    const bytes=new Uint8Array(await response.arrayBuffer());
    if(bytes.byteLength>32*1024*1024)throw new Error("Publication too large");
    // Some static hosts transparently decode content-encoded gzip.
    const data=(bytes[0]===0x1f&&bytes[1]===0x8b
      ? await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).json()
      : JSON.parse(new TextDecoder().decode(bytes))) as Bundle;
    return validateBundle(data);
  };
  if(remote){try{return {bundle:await read(remote+"/v1/bundle",AbortSignal.any([signal??new AbortController().signal,AbortSignal.timeout(4500)])),mode:"api"}}catch{if(signal?.aborted)throw new DOMException("Aborted","AbortError")}}
  return {bundle:await read("/atlas-bundle.json.gz"),mode:"snapshot"};
}
export function normalize(weights:number[]):number[]{
  if(weights.length!==4 || weights.some(w=>!Number.isFinite(w)||w<0)||Math.max(...weights)<=0) throw new Error("Choose at least one positive weight");
  const scaled=weights.map(v=>v/Math.max(...weights));const sum=scaled.reduce((a,b)=>a+b,0);
  return scaled.map(v=>v/sum);
}
const sum=(v:number[])=>v.reduce((a,b)=>a+b,0);
export function scoreFeature(f:Feature,w:number[]){
  const coverage=sum(w.map((wi,i)=>f.s[i]===null?0:wi));
  if(coverage<=0)return null;
  const contributions=w.map((wi,i)=>f.s[i]===null?null:100*wi*f.s[i]!);
  const score=100*sum(w.map((wi,i)=>wi*(f.s[i]??0)));
  return {name:f.name,score,coverage,observed_similarity:score/coverage,score_possible_max:Math.min(100,score+100*(1-coverage)),
    partial_interval_min:100*sum(w.map((wi,i)=>wi*f.lo[i])),partial_interval_max:100*sum(w.map((wi,i)=>wi*f.hi[i])),
    error_weight_coverage:sum(w.map((wi,i)=>f.errors[i]?wi:0)),contributions,similarities:f.s};
}
const compareName=(a:string,b:string)=>a<b?-1:a>b?1:0;
export function rankBundle(b:Bundle,weights:number[]):Rank[]{
  const w=normalize(weights), candidates=b.features.filter(f=>f.candidate);
  const ranked=(ws:number[])=>candidates.map(f=>scoreFeature(f,ws)).filter((r):r is NonNullable<typeof r>=>r!==null)
    .sort((a,b)=>b.score-a.score||b.coverage-a.coverage||compareName(a.name,b.name));
  const base=ranked(w);const ranks=new Map(base.map(r=>[r.name,[] as number[]]));
  for(const factors of b.ranking.scenario_factors){
    ranked(normalize(w.map((v,i)=>v*factors[i]))).forEach((r,i)=>ranks.get(r.name)?.push(i+1));
  }
  const v1=new Map(b.ranking.v1_comparison.map(r=>[r.pl_name,r.v1_rank]));
  return base.map((r,i)=>{
    const hist=ranks.get(r.name)!.sort((a,b)=>a-b),mid=Math.floor(hist.length/2);
    return {...r,rank:i+1,v1_rank:v1.get(r.name)??null,best_rank:hist[0],median_rank:hist.length%2?hist[mid]:(hist[mid-1]+hist[mid])/2,worst_rank:hist.at(-1)!,top10_fraction:hist.filter(x=>x<=10).length/hist.length};
  });
}
export function insolationSummary(planets: Planet[]) {
  const differences: number[] = [];
  for (const p of planets) {
    const {pl_rade: radius, pl_insol: flux, st_lum: luminosity, pl_orbsmax: distance} = p;
    if (radius === null || typeof flux !== "number" || flux <= 0 ||
        typeof luminosity !== "number" || typeof distance !== "number" || distance <= 0) continue;
    const difference = Math.abs(10 ** luminosity / distance ** 2 - flux) / flux * 100;
    if (Number.isFinite(difference)) differences.push(difference);
  }
  differences.sort((a, b) => a - b);
  const count = differences.length, mid = Math.floor(count / 2);
  return {
    count,
    mean: count ? sum(differences) / count : null,
    median: count ? (count % 2 ? differences[mid] : (differences[mid - 1] + differences[mid]) / 2) : null,
  };
}

export const fmt=(v:Scalar|undefined,digits=2)=>v===null||v===undefined?"—":typeof v==="number"?(v!==0&&Math.abs(v)<10**(-digits)?v.toExponential(1):v.toLocaleString("en-US",{maximumFractionDigits:digits})):v;
export const percent=(v:number,digits=0)=>`${(v*100).toFixed(digits)}%`;
export function download(name:string,content:string,type="text/csv"){
  const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);
}
export const csvCell=(v:Scalar|undefined)=>{
  const value=typeof v==="string"&&/^[\t\r\n=+@-]/.test(v)?"'"+v:String(v??"");
  return `"${value.replaceAll('"','""')}"`;
};
