"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {Orbit,Menu,X,ArrowUpRight} from "lucide-react";
import {useState} from "react";
import {useData} from "./provider";
const links=[["/","Home"],["/explorer/","Explorer"],["/analysis/","Observatory"],["/candidates/","Top candidates"],["/methodology/","Methodology"]];
export function Nav(){
 const path=usePathname(),[open,setOpen]=useState(false);const {bundle,mode}=useData();
 return <header className={path==="/"?"site-nav site-nav-gateway":"site-nav"}><Link className="brand" href="/" aria-label="Atlas home"><Orbit size={28} strokeWidth={1.3}/><span>ATLAS</span></Link>
 <button className="mobile-menu icon-button" onClick={()=>setOpen(v=>!v)} aria-label={open?"Close navigation":"Open navigation"} aria-expanded={open}>{open?<X/>:<Menu/>}</button>
 <nav aria-label="Main navigation" className={open?"nav-links open":"nav-links"}>{links.map(([href,title])=><Link key={href} href={href} aria-current={(path===href||path+"/"===href)?"page":undefined} onClick={()=>setOpen(false)}>{title}</Link>)}</nav>
 <div className="nav-status">{bundle&&<span title={mode==="api"?"Data received from the API":"Last saved NASA catalog; no live connection required"}><i className="status-dot"/>{mode==="api"?"Live API":"NASA data · "+bundle.fetched_at.slice(0,10)}</span>}<a className="github" href="https://github.com/abdirahmanny/nasa-exoplanet-analysis/tree/atlas-v2" target="_blank" rel="noreferrer">GitHub <ArrowUpRight size={13}/></a></div></header>;
}
export function Footer(){return <footer className="footer"><Link className="brand" href="/"><Orbit size={22}/><span>ATLAS</span></Link><span>Developed by Abdirahman Ahmed · Data from <a href="https://exoplanetarchive.ipac.caltech.edu/" target="_blank" rel="noreferrer">NASA Exoplanet Archive</a></span><Link href="/methodology/">Methodology & limitations</Link></footer>}
