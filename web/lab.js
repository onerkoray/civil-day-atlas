"use strict";
const {events,summary}=__LEDGER__;
const el=id=>document.getElementById(id);
const value=id=>el(id).value;
const set=(id,x)=>el(id).textContent=x;
const format=x=>Number(x.toFixed(5)).toString();
const percent=x=>x===1?"100%":x>.99999?">99.999%":Number((100*x).toFixed(3))+"%";
const clock=t=>new Date(t).toISOString().slice(0,19).replace("T"," ");
const cases=[
  [2684,"2024b","pulse",0],[27365,"2021b","weekly",0],
  [12728,"2020b","daily",4],[2684,"2024b","daily",0]
];
const ids=["zone","pair","period","signal","offset","phase"];
let series=[],active;
for (const z of [...new Set(events.map(r=>r.zone))].sort())el("zone").add(new Option(z,z));
function options(){
  el("pair").replaceChildren();
  events.forEach((e,i)=>{
    if(e.zone===value("zone"))el("pair").add(new Option(`${e.start_date} · ${e.previous} → ${e.version}`,i));
  });
}
function timestamps(s,p,o){
  const values=new Set();
  for(const chunk of s.split("|")){
    const [a,b]=chunk.split(":").map(Number);
    for(let i=Math.ceil((a-o)/p); i*p+o<b; ++i)values.add(i);
  }
  return values;
}
function paint(){
  active=events[Number(value("pair"))];
  const e=active,p=Number(value("period")),signal=value("signal");
  el("offset").max=p-1;
  const o=Number(value("offset")), day=Date.parse(e.start_date+"T00:00:00Z");
  const x=timestamps(e.old_window,p,o),y=timestamps(e.new_window,p,o);
  const all=[...new Set([...x,...y])].sort((a,b)=>a-b);
  const time=i=>day+(p*i+o)*1000;
  const cycle=signal==="daily"||signal==="weekly",period=(signal==="daily"?1:7)*86400/p;
  const control=el("phase");
  control.max=cycle?period-1:all.length-1;
  control.disabled=signal==="constant";
  const phase=Number(value("phase"));
  set("phaseText",cycle?"Cycle trough index":signal==="dip"?"Dip position":"Peak position");
  set("phaseOut",cycle?phase+" / "+(period-1):control.disabled?"Fixed":clock(time(all[phase])).slice(5)+" UTC");
  set("offsetOut",String(Math.floor(o/60)).padStart(2,"0")+" m "+String(o%60).padStart(2,"0")+" s");
  function signalAt(i){
    if(cycle){const r=((i-phase)%period+period)%period;return Math.min(r,period-r)}
    return Number(signal==="constant"||(signal==="pulse"?i===all[phase]:i!==all[phase]));
  }
  const scale=cycle?period/2:1;
  series=all.map(i=>({i,utc:new Date(time(i)).toISOString().replace(".000Z","Z"),v:signalAt(i),type:x.has(i)?(y.has(i)?"shared":"removed"):"added"}));
  set("heading",e.zone);
  set("when",e.start_date+" · "+e.n_dates.toLocaleString("en-US")+" date"+(e.n_dates===1?"":"s")+" in block");
  el("plot").innerHTML=series.map(r=>`<i class="${r.type}" style="height:${Math.max(2,r.v/scale*100)}%" title="${r.utc} · ${format(r.v/scale)} · ${r.type}"></i>`).join("");
  el("times").innerHTML=[all[0],all.at(-1)].map(i=>`<span>${clock(time(i)).slice(5)} UTC</span>`).join("");
  el("bands").innerHTML=[x,y].map((s,j)=>`<div class="pair">${j?e.version:e.previous}<span>${s.size} points</span></div><div class="band">${series.map(r=>`<i class="${s.has(r.i)?r.type:"blank"}"></i>`).join("")}</div>`).join("");
  const common=x.size+y.size-all.length,bound=Math.max(x.size,y.size)-common;
  set("caption",`${common} shared · ${x.size-common} removed · ${y.size-common} added. Each bar is one UTC point. A short mark represents zero.`);
  const agg=s=>{
    const values=series.filter(r=>s.has(r.i)).map(r=>r.v);
    const sum=values.reduce((a,b)=>a+b,0);
    return [sum/scale/s.size,sum/scale,Math.min(...values)/scale,Math.max(...values)/scale];
  };
  const before=agg(x),after=agg(y),metrics=["Mean","Sum","Min","Max"];
  const changed=metrics.filter((_,i)=>Math.abs(after[i]-before[i])>1e-12);
  el("results").innerHTML=`<table><thead><tr><th>Metric</th><th>${e.previous}</th><th>${e.version}</th><th>Δ</th></tr></thead><tbody>${metrics.map((m,i)=>{
    const d=after[i]-before[i];
    return `<tr><td>${m}</td><td>${format(before[i])}</td><td>${format(after[i])}</td><td class="${changed.includes(m)?"delta":""}">${d>1e-12?"+":""}${format(d)}</td></tr>`;
  }).join("")}</tbody></table>`;
  set("interpret",bound===0?"Both editions select exactly the same points at this sampling offset.":changed.length===0?"The selected points differ, but all four results agree for this signal.":(x.size===y.size?"Equal counts, different points. ":"Different point counts. ")+changed.length+" of 4 results change. Δ is the later edition minus the earlier one.");
  el("limits").innerHTML=`<b>Largest possible changes · values in [0, 1]</b><p>Mean ${format(bound/Math.max(x.size,y.size))} &nbsp; · &nbsp; Sum ${bound}<br>Min or max ${Number(bound>0)}</p>`;
  el("save").dataset.scale=scale;
  for(const b of el("examples").children){
    const [id,version,s,q]=cases[b.dataset.demo];
    b.setAttribute("aria-pressed",e.block===id&&e.version===version&&s===signal&&q===phase&&p===3600&&o===0);
  }
}
function pick(i,s,q){
  el("zone").value=events[i].zone;options();el("pair").value=i;
  el("signal").value=s;el("period").value=3600;el("offset").value=0;
  el("phase").max=671;el("phase").value=q;paint();
}
function example(n){
  const [id,v,s,q]=cases[n];
  pick(events.findIndex(e=>e.block===id&&e.version===v),s,q);
}
for(const b of el("examples").children)b.onclick=()=>example(b.dataset.demo);
for(const id of ids)el(id).oninput=()=>{
  if(id==="zone")options();
  if(id!=="phase"&&id!=="offset")el("phase").value=0;
  if(id==="period")el("offset").value=0;
  paint();
};
function compare(){
  const rows=["<b>Signal</b><b>Hourly</b><b>15 minutes</b>"];
  for(const o of el("signal").options){
    rows.push(`<span>${o.text}</span>`);
    for(const p of [3600,900]){
      const x=summary.find(r=>r.signal===o.value&&r.cadence_s===p&&r.measure===value("metric")).change_share;
      rows.push(`<div class="track" title="${(100*x).toFixed(8)}%"><i><u style="width:${x*100}%;min-width:${x>0?3:0}px"></u></i><span>${percent(x)}</span></div>`);
    }
  }
  el("compare").innerHTML=rows.join("");
}
el("metric").oninput=compare;
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
el("save").onclick=()=>{
  const csv="utc,value\r\n"+series.map(r=>r.utc+","+Number((r.v/Number(el("save").dataset.scale)).toFixed(15))).join("\r\n")+"\r\n";
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  a.download=`cda-${active.block}-${active.version}-${value("signal")}-${value("period")}-${value("offset")}-${value("phase")}.csv`;
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
};
const index=events.findIndex(e=>location.hash==="#"+e.block+"-"+e.version);
if(index<0)example(2);else pick(index,"weekly",0);
compare();
