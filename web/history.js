"use strict";
const {steps,events}=__LEDGER__;
const el=id=>document.getElementById(id);
const num=n=>n.toLocaleString("en-US");
const span=s=>Math.floor(s/3600)+" h"+(s%3600?" "+s%3600/60+" min":"");
let rows=[],pos=0;
const years=new Map();
const max=Math.max(...steps.map(x=>x.changed));
for(const s of steps){
  const year=s.version.slice(0,4);
  years.set(year,(years.get(year)||0)+1);
  const b=document.createElement("button");
  b.title=`${s.previous} → ${s.version} · ${num(s.changed)} zone-dates`;
  b.setAttribute("aria-label",b.title);
  b.dataset.version=s.version;
  if(!s.changed)b.className="zero";
  b.innerHTML=`<i style="height:${s.changed?Math.max(3,100*Math.sqrt(s.changed/max)):2}%"></i>`;
  b.onclick=()=>choose(s.version);
  el("bars").append(b);
  el("version").add(new Option(s.version+" · "+num(s.changed),s.version));
}
for(const [year,n] of years){
  const label=document.createElement("span");
  label.style.flex=n;label.textContent=year;el("years").append(label);
}
for(const z of [...new Set(events.map(r=>r.zone))].sort())el("zone").add(new Option(z,z));
function paint(){
  const r=rows[pos];
  el("prev").disabled=!pos;
  el("next").disabled=pos+1>=rows.length;
  el("save").disabled=!rows.length;
  el("count").textContent=rows.length?`Block ${pos+1} of ${rows.length} · ${num(rows.reduce((n,r)=>n+r.n_dates,0))} zone-date changes`:"0 blocks";
  if(!r){
    el("detail").innerHTML="<p>No changes match this selection. Choose another release or reset all filters.</p>";
    return;
  }
  const epoch=Date.parse(r.start_date+"T00:00:00Z");
  const iso=s=>new Date(epoch+s*1000).toISOString().slice(0,19).replace("T"," ");
  const parse=s=>s==="skipped"?[]:s.split("|").map(x=>x.split(":").map(Number));
  const a=parse(r.old_window),b=parse(r.new_window);
  const values=[...a,...b].flat();
  const start=Math.min(...values)-1200, width=Math.max(...values)+1200-start;
  function bar(v,p,seconds,ticks){
    const marks=p.map(([l,h])=>`<i style="left:${100*(l-start)/width}%;width:${100*(h-l)/width}%"></i>`).join("");
    const lines=p.map(([l,h])=>iso(l)+" → "+iso(h)).join("<br>")||"Skipped";
    return `<div class="range"><div><strong>${v}</strong><br>${span(seconds)}</div><div><div class="series">${marks}</div><small>${lines} · ${ticks} hourly points</small></div></div>`;
  }
  const other=events.filter(t=>t.block===r.block&&t.version!==r.version);
  el("detail").innerHTML=`<div class="pair"><div><div class="kicker">${r.previous} → ${r.version}</div><h2>${r.zone}</h2>
    <p>${r.start_date}${r.n_dates>1?" through "+iso((r.n_dates-1)*86400).slice(0,10)+" · "+num(r.n_dates)+" dates":""}</p></div>
    <div class="badge">${r.kind==="duration"?"Duration changed":"Same duration · different hours"}</div></div>
    <div class="legend"><a href="Lab.html#${r.block}-${r.version}">Run this case in the lab ↗</a> &nbsp; · &nbsp; UTC intervals for ${r.start_date} · same scale</div>
    <div>${bar(r.previous,a,r.old_s,r.old_ticks)}${bar(r.version,b,r.new_s,r.new_ticks)}</div>
    <p>Per date &nbsp; <b>${span(r.shared_s)}</b> shared &nbsp; · &nbsp; ${span(r.removed_s)} removed &nbsp; · &nbsp; ${span(r.added_s)} added</p>
    ${other.map(t=>`<p style="margin-top:10px">Also revised in <button data-related="${t.version}">${t.version} → ${span(t.new_s)}</button></p>`).join("")}`;
  for(const button of el("detail").querySelectorAll("button"))button.onclick=()=>choose(button.dataset.related,r.zone,"",r.start_date);
}
function choose(v="",z="",kind="",date=""){
  el("version").value=v;el("zone").value=z;el("kind").value=kind;
  for(const b of el("bars").children)b.setAttribute("aria-pressed",b.dataset.version===v);
  const s=steps.find(t=>t.version===v);
  el("caption").textContent=s?`${s.previous} → ${v} · ${num(s.changed)} changes across ${s.zones} zones · ${s.duration} changed in length`:"12 of 32 release transitions changed at least one date.";
  rows=events.filter(r=>(!v||r.version===v)&&(!z||r.zone===z)&&(!kind||r.kind===kind));
  pos=Math.max(0,rows.findIndex(r=>r.start_date===date));paint();
}
el("reset").onclick=()=>choose();
for(const id of ["zone","version","kind"])el(id).onchange=()=>choose(el("version").value,el("zone").value,el("kind").value);
el("next").onclick=()=>{pos++;paint()};
el("prev").onclick=()=>{pos--;paint()};
const cases=[["2022b","Asia/Tehran","","1977-10-20"],["2024b","America/Cancun","membership","1983-01-04"],["2022b","Asia/Tehran","","1979-05-27"]];
for(const b of el("examples").children)b.onclick=()=>choose(...cases[b.dataset.case]);
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
el("save").onclick=()=>{
  const fields=Object.keys(rows[0]);
  const csv=[fields.join(","),...rows.map(r=>fields.map(k=>r[k]).join(","))].join("\r\n")+"\r\n";
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  link.download="civil-day-revisions.csv";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);
};
choose(...cases[0]);
