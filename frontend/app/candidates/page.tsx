"use client";

import Link from "next/link";
import {ArrowUpRight} from "lucide-react";
import {useMemo} from "react";
import {DataGate,useData} from "@/components/provider";
import {fmt,percent,rankBundle} from "@/lib/data";
import type {Planet,Rank} from "@/lib/types";

const measures=[["Radius","pl_rade","Earth radii"],["Stellar flux","pl_insol","Earth flux"],["Mass","pl_bmasse","Earth masses"],["Equilibrium temperature","pl_eqt","K"]] as const;

function Measures({planet,rank}:{planet:Planet;rank:Rank}) {
  return <div className="candidate-measures">{measures.map(([label,key,unit],i)=><div key={key}>
    <span>{label}</span><strong>{fmt(planet[key])} <small>{unit}</small></strong>
    <div className="score-track"><i style={{width:(rank.similarities[i]??0)*100+"%"}}/></div>
    <small>{rank.similarities[i]===null?"Not used in score":percent(rank.similarities[i]!)+" feature similarity"}</small>
  </div>)}</div>;
}

function Details({planet,rank}:{planet:Planet;rank:Rank}) {
  return <><p className="candidate-summary">{planet.pl_rade!==null&&planet.pl_insol!==null?planet.pl_name+" is "+fmt(planet.pl_rade)+" times Earth’s radius and receives "+fmt(planet.pl_insol*100,0)+"% of Earth’s stellar energy. ":""}{planet.pl_bmassprov==="M-R relationship"?"Its mass is inferred from radius, rather than directly measured.":""}</p><Measures planet={planet} rank={rank}/><dl className="measure-list candidate-facts">
    <div><dt>Host star</dt><dd>{planet.hostname??"Unknown"}</dd></div>
    <div><dt>Distance from Earth</dt><dd>{planet.sy_dist===null?"Unknown":fmt(planet.sy_dist*3.26156,1)+" light-years"}</dd></div>
    <div><dt>Orbital period</dt><dd>{fmt(planet.pl_orbper)} days</dd></div>
    <div><dt>Discovery</dt><dd>{fmt(planet.disc_year,0)} · {fmt(planet.discoverymethod)}</dd></div>
    <div><dt>Mass source</dt><dd>{fmt(planet.pl_bmassprov)}</dd></div>
    <div><dt>Weighted data coverage</dt><dd>{percent(rank.coverage)}</dd></div>
  </dl><Link className="button secondary" href={"/analysis/?planet="+encodeURIComponent(planet.pl_name)}>Locate in observatory <ArrowUpRight size={15}/></Link></>;
}

function Candidates() {
  const {bundle,planets}=useData(),b=bundle!;
  const ranks=useMemo(()=>rankBundle(b,b.ranking.defaults),[b]);
  const lookup=useMemo(()=>new Map(planets.map(p=>[p.pl_name,p])),[planets]);
  const winner=ranks[0],former=ranks.find(r=>r.v1_rank===1);
  if(!winner)return <p>No candidates match the current screening criteria.</p>;
  const winnerPlanet=lookup.get(winner.name)!;
  return <>
    <section id="candidate-1" className="candidate-winner panel">
      <div className="candidate-portrait" style={{backgroundImage: 'linear-gradient(90deg,#0b1322 0%,#0b1322 44%,#0b1322bf 54%,#0b13222a 72%,transparent 100%),url("'+(winner.name==="Kepler-1649 c"?"/atlas-candidate.webp":"/atlas-horizon.webp")+'")'}}>
        <div><p className="eyebrow">Highest-ranked candidate</p><h2>{winner.name}</h2><p>Earth similarity <strong className="winner-score">{fmt(winner.score,1)}<small>/100</small></strong></p></div>
        <span className="candidate-art-note">Artist’s impression · appearance unknown</span>
      </div>
      <div className="candidate-body"><Details planet={winnerPlanet} rank={winner}/></div>
    </section>
    <div className="runner-up-grid">{ranks.slice(1,3).map(rank=><section key={rank.name} id={"candidate-"+rank.rank} className="panel runner-up"><div className="candidate-title"><div><p className="eyebrow">Rank {rank.rank}</p><h2>{rank.name}</h2></div><strong className="winner-score">{fmt(rank.score,1)}<small>/100</small></strong></div><Details planet={lookup.get(rank.name)!} rank={rank}/></section>)}</div>
    {former&&former.rank!==1&&<section className="panel ranking-change"><h2>Why did the original winner change?</h2><p>{former.name} ranked first using V1’s radius and stellar flux criteria. Under the four-feature V2 score, it ranks {former.rank} with {fmt(former.score,1)}/100 and {percent(former.coverage)} weighted data coverage. {former.similarities[2]===null?"Its reported mass is not used in scoring; the full mass weight is therefore unavailable. ":""}V2 rewards candidates with usable measurements across all four criteria; it does not prove that one world is more habitable.</p><div className="hero-actions"><Link className="button secondary" href={"/analysis/?planet="+encodeURIComponent(former.name)+"&view=similarity"}>Compare scores <ArrowUpRight size={15}/></Link><Link className="text-link" href="/methodology/">How ranking works <ArrowUpRight size={14}/></Link></div></section>}
  </>;
}

export default function CandidatesPage() {
  return <div className="page-wrap space-page candidates-page"><div className="observatory-atmosphere" aria-hidden="true"><i/><b/></div><header className="page-heading"><h1>Promising worlds</h1><p>Atlas’s three highest-ranked candidates under the default similarity weights. Scores describe measured similarities to Earth, not the likelihood of life.</p></header><DataGate><Candidates/></DataGate></div>;
}
