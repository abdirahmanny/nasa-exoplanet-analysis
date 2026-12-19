"use client";
import {DataGate,useData} from "@/components/provider";
export default function Analysis(){const {bundle}=useData();return <div className="page-wrap"><header className="page-heading"><h1>Observatory</h1><p>Explore planetary measurements, scores and clusters.</p></header><DataGate><div className="panel">{bundle?.clusters.eligible_rows.toLocaleString()} planets eligible for clustering</div></DataGate></div>}
