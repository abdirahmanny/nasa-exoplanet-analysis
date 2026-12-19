"use client";
import Link from "next/link";
import {ArrowUpRight,Info} from "lucide-react";
import type {Planet,Feature} from "@/lib/types";
import {fmt,percent,scoreFeature,normalize} from "@/lib/data";

const properties:[string,string,string][]=[["Radius","pl_rade","R⊕"],["Stellar flux","pl_insol","S⊕"],["Best mass","pl_bmasse","M⊕"],["Eq. temperature","pl_eqt","K"],["Orbital period","pl_orbper","days"],["Distance","sy_dist","pc"],["Stellar temp.","st_teff","K"],["Host mass","st_mass","M☉"],["Right ascension","ra","°"],["Declination","dec","°"]];
export function PlanetProfile({planet,feature,weights,link=false}:{planet:Planet;feature:Feature;weights:number[];link?:boolean}){
 const s=scoreFeature(feature,normalize(weights));
 return <div className="planet-profile">
  <div className="profile-identity"><div className="eyebrow">Selected planet</div><h2>{planet.pl_name}</h2><p>{planet.hostname??"Host unavailable"}{planet.disc_year? " · "+planet.disc_year:""}</p><span className={feature.candidate?"candidate-tag":"neutral-tag"}>{feature.candidate?"Screened candidate":"Catalog planet"}</span></div>
  {s&&<div className="profile-score"><div><span>Earth similarity</span><strong>{fmt(s.score,1)}<small>/100</small></strong></div><div className="score-track"><i style={{width:s.score+"%"}}/></div><div className="profile-coverage"><span>Weighted coverage</span><b>{percent(s.coverage)}</b></div><div className="profile-coverage"><span>Partial score bounds</span><b>{fmt(s.partial_interval_min,1)} – {fmt(s.partial_interval_max,1)}</b></div></div>}
  <dl className="measure-list">{properties.map(([label,key,unit])=><div key={key}><dt>{label}</dt><dd>{fmt(planet[key])}{planet[key]!==null&&planet[key]!==undefined&&<small> {unit}</small>}</dd></div>)}</dl>
  <div className="profile-foot">{planet.sy_dist!==null&&<span>Distance from Earth: {fmt(planet.sy_dist*3.26156,1)} light-years</span>}<span>Discovery: {fmt(planet.discoverymethod)}</span><span>Mass provenance: {fmt(planet.pl_bmassprov)}</span>{planet.pl_bmassprov==="Msini"&&<span><Info size={13}/> Minimum mass excluded from score.</span>}{planet.pl_bmassprov==="M-R relationship"&&<span><Info size={13}/> Model-derived mass estimate.</span>}</div>
  {link&&<Link className="button secondary profile-link" href={"/analysis/?planet="+encodeURIComponent(planet.pl_name)}>Open in observatory <ArrowUpRight size={15}/></Link>}
 </div>;
}
