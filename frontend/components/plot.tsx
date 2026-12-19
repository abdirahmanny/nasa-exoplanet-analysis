"use client";
import {useEffect,useMemo,useRef,useState,type PointerEvent,type MouseEvent} from "react";
import type {Bundle,Planet} from "@/lib/types";
export type ViewMode="sky"|"features"|"pca";
type Point={name:string;x:number;y:number;candidate:boolean;cluster:number};
type Mark=Point&{px:number;py:number};
const hues=["#a7b8e5","#778cbd","#c2a9c5","#8ca6a1","#cca980","#a3a8cc"];
export function ObservatoryPlot({bundle,planets,selected,onSelect,mode,only}:{bundle:Bundle;planets:Planet[];selected:string;onSelect:(s:string)=>void;mode:ViewMode;only:boolean}){
 const canvas=useRef<HTMLCanvasElement>(null),halo=useRef<HTMLSpanElement>(null),marks=useRef<Mark[]>([]),[size,setSize]=useState({w:640,h:510}),[hover,setHover]=useState<Mark|null>(null);
 const candidates=useMemo(()=>new Set(bundle.features.filter(f=>f.candidate).map(f=>f.name)),[bundle]);
 const points=useMemo(()=>{
   const model=bundle.clusters.models.kmeans, labels=new Map(bundle.clusters.points.map((p,i)=>[p.pl_name,model?.labels[i]??-1]));
   if(mode==="pca")return bundle.clusters.points.filter(p=>!only||candidates.has(p.pl_name)).map(p=>({name:p.pl_name,x:p.pc1,y:p.pc2,candidate:candidates.has(p.pl_name),cluster:labels.get(p.pl_name)??-1}));
   return planets.flatMap(p=>{
     if(only&&!candidates.has(p.pl_name))return[];
     if(mode==="sky"&&p.ra!==null&&p.dec!==null)return[{name:p.pl_name,x:p.ra,y:p.dec,candidate:candidates.has(p.pl_name),cluster:labels.get(p.pl_name)??-1}];
     if(mode==="features"&&p.pl_rade!==null&&p.pl_insol!==null&&p.pl_rade>0&&p.pl_insol>0)return[{name:p.pl_name,x:Math.log10(p.pl_rade),y:Math.log10(p.pl_insol),candidate:candidates.has(p.pl_name),cluster:labels.get(p.pl_name)??-1}];
     return[];
   })
 },[bundle,planets,mode,only,candidates]);
 useEffect(()=>{const c=canvas.current!;const observer=new ResizeObserver(entries=>{const r=entries[0].contentRect;setSize({w:r.width,h:r.height})});observer.observe(c);return()=>observer.disconnect()},[]);
 useEffect(()=>{setHover(null)},[mode,only,selected]);
 useEffect(()=>{
   if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
   const animation=canvas.current?.animate([{opacity:.35},{opacity:1}],{duration:350,easing:"ease-out"});
   return()=>animation?.cancel();
 },[mode]);
 useEffect(()=>{
   const c=canvas.current!,dpr=Math.min(window.devicePixelRatio||1,2),w=size.w,h=size.h;c.width=Math.round(w*dpr);c.height=Math.round(h*dpr);
   const ctx=c.getContext("2d")!;ctx.scale(dpr,dpr);ctx.clearRect(0,0,w,h);ctx.font="10px ui-monospace, monospace";ctx.textAlign="center";ctx.textBaseline="middle";
   const line=(x:number,y:number,xx:number,yy:number,color="#263249")=>{ctx.strokeStyle=color;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(xx,yy);ctx.stroke()};
   const circle=(x:number,y:number,r:number)=>{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.stroke()};
   let project:(p:Point)=>{px:number;py:number};
   if(mode==="sky"){
     const cx=w/2,cy=h/2,r=Math.max(30,Math.min(w,h)/2-41);
     const gradient=ctx.createRadialGradient(cx,cy,0,cx,cy,r);gradient.addColorStop(0,"#121e35");gradient.addColorStop(1,"#0a101d");ctx.fillStyle=gradient;ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);ctx.fill();
     ctx.strokeStyle="#344360";for(let i=1;i<=6;i++){circle(cx,cy,r*i/6);if(i<6){ctx.fillStyle="#7587ab";ctx.fillText(String(90-30*i)+"°",cx+9,cy-r*i/6+8)}}
     for(let ra=0;ra<360;ra+=30){const a=ra*Math.PI/180-Math.PI/2;line(cx,cy,cx+Math.cos(a)*r,cy+Math.sin(a)*r);ctx.fillStyle="#8493b5";ctx.fillText(ra/15+"h",cx+Math.cos(a)*(r+18),cy+Math.sin(a)*(r+18))}
     project=p=>{const a=p.x*Math.PI/180-Math.PI/2,rr=(90-p.y)/180*r;return{px:cx+Math.cos(a)*rr,py:cy+Math.sin(a)*rr}};
     ctx.fillStyle="#c3ceeb";ctx.font="9px ui-monospace, monospace";ctx.fillText("North celestial pole",cx,cy+13);ctx.strokeStyle="#c3ceeb";circle(cx,cy,3);
   }else{
     const left=56,right=w-20,top=24,bottom=h-46;
     const xs=points.map(p=>p.x),ys=points.map(p=>p.y);if(mode==="features"){xs.push(0);ys.push(0)};
     const rawMinX=xs.length?Math.min(...xs):0,rawMaxX=xs.length?Math.max(...xs):1,rawMinY=ys.length?Math.min(...ys):0,rawMaxY=ys.length?Math.max(...ys):1;
     const padX=Math.max(.1,(rawMaxX-rawMinX)*.05),padY=Math.max(.1,(rawMaxY-rawMinY)*.05);
     const minX=rawMinX-padX,maxX=rawMaxX+padX,minY=rawMinY-padY,maxY=rawMaxY+padY;
     project=p=>({px:left+(p.x-minX)/(maxX-minX)*(right-left),py:bottom-(p.y-minY)/(maxY-minY)*(bottom-top)});
     ctx.fillStyle="#0a101d";ctx.fillRect(left,top,right-left,bottom-top);
     for(let i=0;i<=5;i++){const px=left+(right-left)*i/5,py=bottom-(bottom-top)*i/5;line(px,top,px,bottom);line(left,py,right,py);ctx.fillStyle="#8493b5";const tx=minX+(maxX-minX)*i/5,ty=minY+(maxY-minY)*i/5;const tick=(v:number)=>mode==="features"?Number((10**v).toPrecision(2)).toLocaleString("en-US",{maximumSignificantDigits:2}):v.toFixed(1);ctx.fillText(tick(tx),px,bottom+13);ctx.textAlign="right";ctx.fillText(tick(ty),left-7,py);ctx.textAlign="center"}
     ctx.fillStyle="#aab9d6";ctx.fillText(mode==="features"?"Radius (Earth radii, log scale)":"Principal component 1",w/2,h-11);ctx.save();ctx.translate(13,h/2);ctx.rotate(-Math.PI/2);ctx.fillText(mode==="features"?"Stellar energy (Earth flux, log scale)":"Principal component 2",0,0);ctx.restore();

   }
   const rendered=points.map(p=>({...p,...project(p)}));marks.current=rendered;
   for(const p of rendered){const bright=p.candidate||mode==="pca";ctx.globalAlpha=p.candidate?.94:mode==="pca"?.48:.35;ctx.fillStyle=mode==="pca"?hues[Math.max(0,p.cluster)%hues.length]:p.candidate?"#d1dcf9":"#8294bd";ctx.beginPath();if(mode==="pca"&&p.cluster%3===1){ctx.rect(p.px-1.4,p.py-1.4,2.8,2.8)}else if(mode==="pca"&&p.cluster%3===2){ctx.moveTo(p.px,p.py-2.3);ctx.lineTo(p.px+2.3,p.py+1.8);ctx.lineTo(p.px-2.3,p.py+1.8);ctx.closePath()}else ctx.arc(p.px,p.py,bright?2.0:1.15,0,Math.PI*2);ctx.fill()}
   ctx.globalAlpha=1;
   if(mode==="features"){const e=project({x:0,y:0,name:"Earth",candidate:false,cluster:-1});{ctx.strokeStyle="#e6ebf9";ctx.strokeRect(e.px-4,e.py-4,8,8);ctx.fillStyle="#c3ceeb";ctx.fillText("Earth",e.px+20,e.py-9)}}
   const chosen=rendered.find(p=>p.name===selected);
   // The CSS halo follows the projected position without redrawing the plot every frame.
   if(halo.current){
     halo.current.hidden=!chosen;
     if(chosen){
       halo.current.style.left=chosen.px+"px";
       halo.current.style.top=chosen.py+"px";
     }
   }
   if(chosen){ctx.strokeStyle="#e8efff";ctx.lineWidth=1.5;circle(chosen.px,chosen.py,9);ctx.strokeStyle="#8197ce";circle(chosen.px,chosen.py,15);line(chosen.px-23,chosen.py,chosen.px-13,chosen.py,"#c3ceeb");line(chosen.px+13,chosen.py,chosen.px+23,chosen.py,"#c3ceeb");ctx.font="11px ui-monospace";const label=chosen.name;const labelWidth=ctx.measureText(label).width+14;const lx=Math.min(w-labelWidth/2-3,Math.max(labelWidth/2+3,chosen.px));const ly=Math.max(17,chosen.py-24);ctx.fillStyle="#151b2b";ctx.fillRect(lx-labelWidth/2,ly-10,labelWidth,20);ctx.fillStyle="#e6ebf9";ctx.fillText(label,lx,ly)}
 },[points,mode,selected,size]);
 const nearest=(e:PointerEvent<HTMLCanvasElement>|MouseEvent<HTMLCanvasElement>)=>{const rect=e.currentTarget.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;let best:Mark|null=null,dist=13;for(const p of marks.current){const d=Math.hypot(p.px-x,p.py-y);if(d<dist){dist=d;best=p}}return best};
 const hoveredPlanet=hover?planets.find(p=>p.pl_name===hover.name):null;
 return <div className="plot-frame"><div className="plot-corners" aria-hidden="true"><i/><i/><i/><i/></div><div className="plot-overlay"><span><i className="status-dot"/>{points.length.toLocaleString()} plotted</span><span>{mode==="sky"?"RA / DEC":mode==="pca"?"PCA / 2D":"LOG / LOG"}</span></div><canvas ref={canvas} role="img" aria-label={mode==="sky"?"All-sky polar projection of NASA right ascension and declination. Use the planet selector or candidate list for keyboard selection.":mode==="features"?"Log radius versus stellar flux scatterplot.":"PCA cluster scatterplot."} onPointerMove={e=>setHover(nearest(e))} onPointerLeave={()=>setHover(null)} onClick={e=>{const p=nearest(e);if(p)onSelect(p.name)}} style={{cursor:hover?"pointer":"crosshair"}}/><span ref={halo} className="selection-halo" aria-hidden="true" hidden/>
 {hover&&<div className="plot-tooltip" style={{left:Math.min(size.w-145,Math.max(5,hover.px+12)),top:Math.min(size.h-56,hover.py+12)}}><strong>{hover.name}</strong><span>{mode==="sky"?"RA "+hover.x.toFixed(1)+"°, Dec "+hover.y.toFixed(1)+"°":mode==="pca"?"PC1 "+hover.x.toFixed(2)+", PC2 "+hover.y.toFixed(2):"Radius "+hoveredPlanet?.pl_rade+", Flux "+hoveredPlanet?.pl_insol}</span></div>}
 <div className="plot-legend">{mode==="pca"?<>{bundle.clusters.models.kmeans?.profiles.map(p=><span key={p.cluster}><i className={p.cluster%3===1?"legend-square":p.cluster%3===2?"legend-triangle":"legend-dot"} style={{background:hues[p.cluster%hues.length]}}/> Cluster {p.cluster}</span>)}</>:<><span><i className="legend-dot dim"/> Catalog</span><span><i className="legend-dot"/> Candidate</span></>}{mode==="features"&&<span><i className="legend-square earth-legend"/> Earth (reference)</span>}<span><i className="legend-ring"/> Selected</span></div></div>;
}
