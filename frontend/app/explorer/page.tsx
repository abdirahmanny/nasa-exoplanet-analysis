"use client";
import {useEffect,useMemo,useState,useDeferredValue,useRef} from "react";
import {ArrowDown,ArrowUp,Download,Search,SlidersHorizontal,X} from "lucide-react";
import {DataGate,useData} from "@/components/provider";
import {PlanetProfile} from "@/components/planet-profile";
import {csvCell,download,fmt} from "@/lib/data";
import type {Planet} from "@/lib/types";

const COLS:[string,string,string][]=[["Planet","pl_name",""],["Host star","hostname",""],["Radius","pl_rade","R⊕"],["Flux","pl_insol","S⊕"],["Mass","pl_bmasse","M⊕"],["Temp.","pl_eqt","K"],["Distance","sy_dist","pc"],["Year","disc_year",""]];
const PAGE_SIZE=80;
export default function Explorer(){return <div className="page-wrap explorer-page space-page"><div className="observatory-atmosphere" aria-hidden="true"><i/><b/></div><header className="page-heading"><h1>Exoplanet explorer</h1><p>Search the complete NASA catalog, filter measured properties and inspect individual worlds.</p></header><DataGate><Catalog/></DataGate></div>}
function Catalog(){
 const {bundle,planets}=useData();const b=bundle!;
 const features=useMemo(()=>new Map(b.features.map(f=>[f.name,f])),[b]);
 const [search,setSearch]=useState(""),q=useDeferredValue(search);
 const [only,setOnly]=useState(false),[radius,setRadius]=useState(""),[minFlux,setMinFlux]=useState(""),[maxFlux,setMaxFlux]=useState("");
 const [sort,setSort]=useState("pl_name"),[descending,setDescending]=useState(false),[visibleCount,setVisibleCount]=useState(PAGE_SIZE),[selected,setSelected]=useState<string|null>(null),[showFilters,setShowFilters]=useState(false);
 useEffect(()=>{const params=new URLSearchParams(window.location.search);if(params.get("candidate")==="true")setOnly(true);if(params.get("planet"))setSearch(params.get("planet")!)},[]);
 const invalid=Boolean(minFlux&&maxFlux&&Number(minFlux)>Number(maxFlux));
 const filtered=useMemo(()=>{
   const key=q.trim().toLowerCase();
   const within=(v:number|null,lo:string,hi:string)=>!lo&&!hi||v!==null&&(!lo||v>=Number(lo))&&(!hi||v<=Number(hi));
   return planets.filter(p=>(p.pl_name.toLowerCase().includes(key)||(p.hostname??"").toLowerCase().includes(key))&&(!only||features.get(p.pl_name)?.candidate)&&within(p.pl_rade,"",radius)&&within(p.pl_insol,minFlux,maxFlux))
    .sort((a,c)=>{const x=a[sort],y=c[sort];if(x==null)return y==null?a.pl_name.localeCompare(c.pl_name):1;if(y==null)return -1;const order=typeof x==="number"&&typeof y==="number"?x-y:String(x).localeCompare(String(y));return (descending?-order:order)||a.pl_name.localeCompare(c.pl_name)});
 },[planets,features,q,only,radius,minFlux,maxFlux,sort,descending]);
 const visible=filtered.slice(0,visibleCount);
 const viewport=useRef<HTMLDivElement>(null),sentinel=useRef<HTMLDivElement>(null);
 useEffect(()=>{setVisibleCount(PAGE_SIZE);if(viewport.current)viewport.current.scrollTop=0},[q,only,radius,minFlux,maxFlux,sort,descending]);
 useEffect(()=>{
   const root=viewport.current,target=sentinel.current;
   if(!root||!target||invalid||visibleCount>=filtered.length)return;
   const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting))setVisibleCount(n=>Math.min(n+PAGE_SIZE,filtered.length))},{root,rootMargin:"250px"});
   observer.observe(target);return()=>observer.disconnect();
 },[visibleCount,filtered.length,invalid]);

 const selectedPlanet=planets.find(p=>p.pl_name===selected);
 const reset=()=>{setSearch("");setOnly(false);setRadius("");setMinFlux("");setMaxFlux("")};
 const setFilter=(setter:(v:string)=>void,v:string)=>{setter(v)};
 function exportCSV(){const cols=b.catalog.columns;download("atlas-exoplanets.csv",[cols.map(csvCell).join(","),...filtered.map(p=>cols.map(k=>csvCell(p[k])).join(","))].join("\n"))}
 return <><div className="catalog-toolbar panel"><label className="search-box"><Search size={18}/><input aria-label="Search planets or host stars" placeholder="Search planet or host star..." value={search} onChange={e=>setFilter(setSearch,e.target.value)}/>{search&&<button className="icon-button clear-search" aria-label="Clear search" onClick={()=>setFilter(setSearch,"")}><X size={15}/></button>}</label><label className="checkbox-label"><input type="checkbox" checked={only} onChange={e=>{setOnly(e.target.checked)}}/> Candidates only</label><button className="button secondary" onClick={()=>setShowFilters(v=>!v)} aria-expanded={showFilters}><SlidersHorizontal size={16}/> Filters</button><button className="button secondary" onClick={exportCSV} disabled={!filtered.length||invalid}><Download size={16}/> Export CSV</button></div>
 {showFilters&&<div className="filter-panel panel"><label>Maximum radius (R⊕)<input type="number" min="0" step=".1" value={radius} placeholder="Any" onChange={e=>setFilter(setRadius,e.target.value)}/></label><label>Minimum flux (S⊕)<input type="number" min="0" step=".05" value={minFlux} placeholder="Any" onChange={e=>setFilter(setMinFlux,e.target.value)}/></label><label>Maximum flux (S⊕)<input type="number" min="0" step=".05" value={maxFlux} placeholder="Any" onChange={e=>setFilter(setMaxFlux,e.target.value)}/></label><button className="button secondary" onClick={reset}>Reset filters</button>{invalid&&<p role="alert">Minimum flux cannot exceed maximum flux.</p>}</div>}
 <div className={selectedPlanet?"catalog-grid with-profile":"catalog-grid"}><section className="catalog-table panel"><div className="table-heading"><div><h2>Planet catalog</h2><p aria-live="polite">{fmt(filtered.length,0)} of {fmt(planets.length,0)} records</p></div><span className="small mono muted">{b.fetched_at.slice(0,10)} UTC</span></div>
 <div className="table-scroll catalog-viewport" ref={viewport} tabIndex={0} role="region" aria-label="Scrollable planet catalog"><table><thead><tr>{COLS.map(([label,key,unit])=><th key={key} aria-sort={sort===key?(descending?"descending":"ascending"):"none"}><button onClick={()=>{setDescending(sort===key?!descending:false);setSort(key)}}>{label} {unit&&<small>{unit}</small>}{sort===key&&(descending?<ArrowDown size={12}/>:<ArrowUp size={12}/>)}</button></th>)}</tr></thead><tbody>{!invalid&&visible.map(p=><tr key={p.pl_name} className={selected===p.pl_name?"selected-row":undefined}><td><button className="planet-name" onClick={()=>setSelected(p.pl_name)}>{p.pl_name}{features.get(p.pl_name)?.candidate&&<i title="Screened candidate" aria-hidden="true" className="mini-dot"/>}</button></td>{COLS.slice(1).map(([,key])=><td key={key} className={key==="hostname"?"":"mono"}>{key==="disc_year"?(p[key]??"—"):fmt(p[key])}</td>)}</tr>)}</tbody></table>{(!visible.length||invalid)&&<div className="empty-state">No planets match these filters. <button onClick={reset}>Reset filters</button></div>}{!invalid&&visible.length>0&&<div ref={sentinel} className="catalog-sentinel" aria-hidden="true"/>}</div>
 <div className="catalog-progress"><span aria-live="polite">Showing {fmt(invalid?0:visible.length,0)} of {fmt(filtered.length,0)}</span><span>{visible.length<filtered.length&&!invalid?"Scroll for more planets":"End of results"}</span></div></section>
 {selectedPlanet&&<aside className="panel catalog-profile"><button className="icon-button profile-close" aria-label="Close profile" onClick={()=>setSelected(null)}><X size={17}/></button><PlanetProfile planet={selectedPlanet} feature={features.get(selectedPlanet.pl_name)!} weights={b.ranking.defaults} link/></aside>}</div></>;
}
