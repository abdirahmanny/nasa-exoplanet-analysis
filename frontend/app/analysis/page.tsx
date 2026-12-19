"use client";
import {useEffect,useMemo,useState,useDeferredValue} from "react";
import {Crosshair,Orbit,ChartScatter,Layers,Search,ArrowUpRight} from "lucide-react";
import Link from "next/link";
import {DataGate,useData} from "@/components/provider";
import {PlanetProfile} from "@/components/planet-profile";
import {ObservatoryPlot,type ViewMode} from "@/components/plot";
import {Weights,SimilarityDetails,ClusterDetails,StatisticsDetails,PipelineDetails} from "@/components/analysis-details";
import {fmt,percent,rankBundle} from "@/lib/data";
const tabs=["Overview","Clustering","Similarity","Statistics","Data pipeline"] as const;
type Tab=typeof tabs[number];
export default function Analysis(){return <div className="page-wrap observatory-page"><div className="observatory-atmosphere" aria-hidden="true"><i/><b/></div><header className="obs-header"><div className="page-heading"><h1>Atlas observatory</h1><p>Explore real planetary measurements and the patterns behind them.</p></div><Link className="button secondary" href="/explorer/">Browse catalog <ArrowUpRight size={15}/></Link></header><DataGate><Observatory/></DataGate></div>}
function Observatory(){
 const {bundle,planets,mode:dataMode}=useData();const b=bundle!;
 const [weights,setWeights]=useState(b.ranking.defaults.map(w=>w*100)),deferred=useDeferredValue(weights),[mode,setMode]=useState<ViewMode>("sky"),[tab,setTab]=useState<Tab>("Overview"),[only,setOnly]=useState(false);
 const ranks=useMemo(()=>rankBundle(b,deferred),[b,deferred]);
 const lookup=useMemo(()=>new Map(planets.map(p=>[p.pl_name,p])),[planets]),features=useMemo(()=>new Map(b.features.map(f=>[f.name,f])),[b]);
 const [selected,setSelected]=useState(ranks[0]?.name??planets[0]?.pl_name??""),[query,setQuery]=useState("");
 useEffect(()=>{const target=new URLSearchParams(window.location.search).get("planet");if(target&&lookup.has(target))setSelected(target)},[lookup]);
 const planet=lookup.get(selected)??planets[0],feature=features.get(planet?.pl_name);
 const rankedSelected=ranks.find(r=>r.name===selected);
 const matched=useMemo(()=>query.trim()?planets.filter(p=>p.pl_name.toLowerCase().includes(query.toLowerCase())).slice(0,8):[],[query,planets]);
 const choose=(name:string)=>{setSelected(name);setQuery("")};
 const selectTab=(next:Tab)=>{setTab(next);if(next==="Clustering")setMode("pca")};
 const stale=Date.now()-Date.parse(b.fetched_at)>14*86400*1000;
 return <>
 <div className="obs-summary"><div><span>Catalog</span><strong>{fmt(b.quality.rows,0)}</strong></div><div><span>Candidates</span><strong>{fmt(ranks.length,0)}</strong></div><div><span>Clustered</span><strong>{fmt(b.clusters.eligible_rows,0)}</strong></div><div className="snapshot-status"><i className="status-dot"/><span>{stale?"Snapshot older than 14 days":"Validated snapshot"} · {b.fetched_at.slice(0,10)} UTC</span></div></div>
 <div className="obs-tabs" role="tablist" aria-label="Analysis sections">{tabs.map(t=><button role="tab" aria-selected={tab===t} tabIndex={tab===t?0:-1} aria-controls="analysis-tabpanel" key={t} onKeyDown={e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft"){e.preventDefault();const next=(tabs.indexOf(t)+(e.key==="ArrowRight"?1:tabs.length-1))%tabs.length;selectTab(tabs[next]);(e.currentTarget.parentElement?.children[next] as HTMLButtonElement)?.focus()}}} onClick={()=>selectTab(t)}>{t}</button>)}</div>
 <div className="observatory-grid">
  <aside className="panel target-panel"><div className="panel-header"><span className="panel-label"><Crosshair size={16}/> TARGET PROFILE</span></div><div className="target-search"><label className="search-box"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Find a planet..." aria-label="Find a planet"/></label>{query&&<div className="target-results" role="list">{matched.length?matched.map(p=><button key={p.pl_name} onClick={()=>choose(p.pl_name)}>{p.pl_name}</button>):<span>No matches</span>}</div>}</div>{planet&&feature&&<PlanetProfile planet={planet} feature={feature} weights={deferred}/>}</aside>
  <section className="panel sky-panel"><div className="panel-header"><div><h2>{mode==="sky"?"Celestial map":mode==="features"?"Planetary characteristics":"Cluster projection"}</h2><p>{mode==="sky"?"North-pole projection · measured RA and declination":mode==="features"?"Log-scaled radius vs stellar energy":"Principal component visualization · K-means labels"}</p></div></div><div className="plot-toolbar"><div className="segmented" aria-label="Chart view">{([["sky","Sky",Orbit],["features","Features",ChartScatter],["pca","PCA",Layers]] as const).map(([v,title,Icon])=><button key={v} aria-pressed={mode===v} onClick={()=>setMode(v)}><Icon size={15}/> {title}</button>)}</div><label className="checkbox-label small"><input type="checkbox" checked={only} onChange={e=>setOnly(e.target.checked)}/> Candidates</label></div><ObservatoryPlot bundle={b} planets={planets} selected={selected} onSelect={choose} mode={mode} only={only}/><p className="chart-caption">{mode==="sky"?"Catalog positions are host-system coordinates, not a live telescope view. Overlapping systems can be selected by name.":mode==="features"?"Positive radius and flux measurements plotted; square marker is Earth’s reference.":"PCA compresses standardized, log-transformed features. This is not a spatial sky map."}</p></section>
  <aside className="panel ranking-panel"><div className="panel-header"><div><h2>Candidate rankings</h2><p>Weighted Earth similarity</p></div></div><div className="ranking-list">{ranks.map(r=><button className={selected===r.name?"rank-row active":"rank-row"} key={r.name} onClick={()=>choose(r.name)}><span className="rank-index">{String(r.rank).padStart(2,"0")}</span><span className="rank-name">{r.name}<span className="rank-bar"><i style={{width:r.score+"%"}}/></span></span><strong>{r.score.toFixed(1)}</strong></button>)}</div><div className="ranking-foot">{rankedSelected?<><span>Selected scenario rank</span><strong>{rankedSelected.best_rank}–{rankedSelected.worst_rank}</strong><span>Top-10 scenario fraction</span><strong>{percent(rankedSelected.top10_fraction)}</strong></>:<p>Selected planet is outside the active ranked candidates.</p>}</div><button className="text-link" onClick={()=>selectTab("Similarity")}>View full score analysis <ArrowUpRight size={14}/></button></aside>
 </div>
 <Weights weights={weights} setWeights={setWeights} defaults={b.ranking.defaults}/>
 <div className="analysis-details" id="analysis-tabpanel" role="tabpanel" aria-label={tab}>
 {tab==="Overview"&&<div className="detail-grid"><section className="panel"><h2>Screening overview</h2><p className="detail-subtitle">Candidate criteria are a radius ≤ 1.8 Earth radii and flux of 0.35–1.5 Earth flux, excluding explicit limits.</p><div className="metric-pair"><div><strong>{fmt(b.features.filter(f=>f.screenable).length,0)}</strong><span>Screenable planets</span></div><div><strong>{fmt(b.features.filter(f=>f.candidate).length,0)}</strong><span>Screened candidates</span></div></div><p className="small">Radius approximates size, not composition; energy received does not establish actual surface temperature.</p></section><section className="panel"><h2>Model overview</h2><p className="detail-subtitle">Selected K-means and PCA of four planetary/stellar features.</p><div className="metric-pair"><div><strong>{fmt(b.clusters.models.kmeans?.trial.silhouette,3)}</strong><span>Sampled silhouette</span></div><div><strong>{percent(b.clusters.pca.explained_variance_ratio.reduce((a,c)=>a+c,0),1)}</strong><span>PCA variance</span></div></div><button className="text-link" onClick={()=>selectTab("Clustering")}>Compare model trials <ArrowUpRight size={14}/></button></section></div>}
 {tab==="Similarity"&&<SimilarityDetails bundle={b} ranks={ranks} selected={selected} onSelect={choose}/>}
 {tab==="Clustering"&&<ClusterDetails bundle={b}/>}
 {tab==="Statistics"&&<StatisticsDetails bundle={b} planets={planets}/>}
 {tab==="Data pipeline"&&<PipelineDetails bundle={b} mode={dataMode}/>}
 </div></>;
}
