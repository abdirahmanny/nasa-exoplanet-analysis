"use client";
import {createContext,useContext,useEffect,useMemo,useState,type ReactNode} from "react";
import {fetchBundle,unpack} from "@/lib/data";
import type {Bundle,Planet} from "@/lib/types";
type State={bundle:Bundle|null;planets:Planet[];mode:"api"|"snapshot"|null;loading:boolean;error:string|null;retry:()=>void};
const Context=createContext<State|null>(null);
export function DataProvider({children}:{children:ReactNode}){
 const [bundle,setBundle]=useState<Bundle|null>(null),[mode,setMode]=useState<State["mode"]>(null),[error,setError]=useState<string|null>(null),[loading,setLoading]=useState(true),[attempt,setAttempt]=useState(0);
 useEffect(()=>{const controller=new AbortController();setLoading(true);setError(null);fetchBundle(controller.signal).then(({bundle,mode})=>{setBundle(bundle);setMode(mode);setLoading(false)}).catch(e=>{if(!controller.signal.aborted){setError(e.message);setLoading(false)}});return()=>controller.abort()},[attempt]);
 const planets=useMemo(()=>bundle?unpack(bundle):[],[bundle]);
 return <Context.Provider value={{bundle,planets,mode,error,loading,retry:()=>setAttempt(v=>v+1)}}>{children}</Context.Provider>;
}
export function useData(){const value=useContext(Context);if(!value)throw new Error("Data provider missing");return value}
export function DataGate({children}:{children:ReactNode}){
 const {bundle,loading,error,retry}=useData();
 if(loading&&!bundle)return <section className="state" role="status"><div className="loader"/><h2>Loading the catalog</h2><p>Retrieving the complete NASA snapshot.</p></section>;
 if(error&&!bundle)return <section className="state" role="alert"><h2>Catalog unavailable</h2><p>{error}</p><button className="button" onClick={retry}>Retry</button></section>;
 return <>{children}</>;
}
