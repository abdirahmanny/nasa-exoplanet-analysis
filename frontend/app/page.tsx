"use client";
import Link from "next/link";
import {ArrowRight,ArrowUpRight,Database,Orbit,ChartScatter,Layers} from "lucide-react";
import {useMemo} from "react";
import {useData} from "@/components/provider";
import {fmt,rankBundle} from "@/lib/data";
export default function Home(){
 const {bundle,planets}=useData();
 const featured=useMemo(()=>bundle?rankBundle(bundle,bundle.ranking.defaults).slice(0,3):[],[bundle]);
 const lookup=useMemo(()=>new Map(planets.map(p=>[p.pl_name,p])),[planets]);
 return <div className="gateway-home">
 <section className="hero" aria-labelledby="hero-title">
   <div className="hero-scene" aria-hidden="true"/>
   <div className="hero-shade" aria-hidden="true"/>
   <div className="hero-stars" aria-hidden="true"/>
   <div className="orbital-line orbit-a" aria-hidden="true"/><div className="orbital-line orbit-b" aria-hidden="true"/>
   <div className="comet" aria-hidden="true"/>
   <div className="hero-content"><div className="hero-source"><span className="source-line"/> NASA EXOPLANET ARCHIVE</div>
    <h1 id="hero-title">Beyond Earth,<br/> <em>could life exist?</em></h1>
    <p>Explore worlds beyond our solar system. Atlas uses real NASA data to uncover potentially Earth-like planets through scientific analysis and machine learning.</p>
    <div className="hero-actions"><Link href="/explorer/" className="button hero-primary">Explore exoplanets <ArrowRight size={17}/></Link><Link href="/analysis/" className="button hero-secondary">Open observatory <ArrowUpRight size={16}/></Link></div>
   </div>
   <div className="hero-caption">Artist illustration · not an observed exoplanet</div>
   <div className="hero-bottom"><div className="hero-stat"><span>CONFIRMED PLANETS</span><strong>{bundle?fmt(bundle.quality.rows,0):"—"}</strong></div><div className="hero-stat"><span>HOST STARS</span><strong>{bundle?fmt(bundle.quality.unique_hosts,0):"—"}</strong></div><div className="hero-stat"><span>SCREENED CANDIDATES</span><strong>{bundle?fmt(bundle.ranking.agreement.v2_candidates,0):"—"}</strong></div><div className="hero-stat"><span>SNAPSHOT UPDATED (UTC)</span><strong className="date-stat">{bundle?new Date(bundle.fetched_at).toLocaleDateString("en-US",{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"}):"—"}</strong></div></div>
 </section>
 <section className="home-section"><div className="section-heading"><div><h2>Promising worlds</h2><p>Leading candidates under Atlas’s default similarity weights.</p></div><Link href="/analysis/" className="text-link">Compare rankings <ArrowRight size={16}/></Link></div>
 <div className="feature-grid">{featured.map(r=>{const p=lookup.get(r.name);return <Link key={r.name} href={"/analysis/?planet="+encodeURIComponent(r.name)} className="feature-card"><div className="feature-top"><span className="mono muted">RANK {String(r.rank).padStart(2,"0")}</span><ArrowUpRight size={18}/></div><div className="feature-title"><h3>{r.name}</h3><span className="score-number">{r.score.toFixed(1)}<small>/100</small></span></div><div className="score-track"><i style={{width:r.score+"%"}}/></div><div className="feature-properties"><div><span>Radius</span><strong>{fmt(p?.pl_rade)} R⊕</strong></div><div><span>Stellar flux</span><strong>{fmt(p?.pl_insol)} S⊕</strong></div><div><span>Coverage</span><strong>{Math.round(r.coverage*100)}%</strong></div></div></Link>})}</div>
 <p className="home-note">Similarity scores are exploratory, not probabilities of habitability. <Link href="/methodology/">Read the methodology.</Link></p></section>
 <section className="home-section pipeline-home"><div className="section-heading"><div><h2>From catalog to discovery</h2><p>A reproducible analytical workflow, built on open data.</p></div></div><div className="process-grid">{[[Database,"NASA catalog","Ingest, validate and preserve complete snapshots."],[Layers,"Similarity engine","Compare planetary measurements and account for incomplete data."],[ChartScatter,"Machine learning","Evaluate K-means and DBSCAN; visualize patterns with PCA."]].map(([Icon,title,desc])=>{const I=Icon as typeof Orbit;return <div className="process-item" key={title as string}><I size={24} strokeWidth={1.4}/><h3>{title as string}</h3><p>{desc as string}</p></div>})}</div></section>
 </div>;
}
