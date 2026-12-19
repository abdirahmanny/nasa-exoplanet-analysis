"use client";
import {DataGate,useData} from "@/components/provider";
export default function Explorer(){const {planets}=useData();return <div className="page-wrap"><header className="page-heading"><h1>Exoplanet explorer</h1><p>Browse the complete archive snapshot.</p></header><DataGate><div className="panel">{planets.length.toLocaleString()} confirmed planets · NASA Exoplanet Archive</div></DataGate></div>}
