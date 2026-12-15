"use strict";
const [cases,stations]=__CASES__;
const el=id=>document.getElementById(id);
const set=(id,x)=>el(id).textContent=x;
const fmt=n=>n.toLocaleString("en-US");
const presets=[["71957","1979-09-17"],["98429","1990-07-11"],["80222","1993-03-16"],["76648","1991-10-21"]];
const label=s=>stations.find(r=>r.station===s);
const time=(d,k)=>new Date(Date.parse(d+"T00:00:00Z")+k*3600000).toISOString().replace(".000Z","Z");
const short=t=>t.slice(5,10)+" "+t.slice(11,16);
const temp=t=>t==null?"missing":(t/10).toFixed(1)+" °C";
const cls=["","removed","added","shared"];
let selection=[];
for(const s of [...new Set(cases.map(r=>r[0]))])el("station").add(new Option(s+" · "+label(s).name,s));
function list(s,d){
  el("station").value=s;
  selection=cases.filter(r=>r[0]===s);
  el("date").replaceChildren();
  selection.forEach((r,i)=>el("date").add(new Option(r[1]+" · "+r[2]+" → "+r[3]+(r[6]?" *":""),i)));
  el("date").selectedIndex=Math.max(0,selection.findIndex(r=>r[1]===d));paint();
}
function paint(){
  const index=el("date").selectedIndex;
  const [s,d,old,newer,num,den,gaps,a]=selection[index];
  el("prev").disabled=index===0;el("next").disabled=index===selection.length-1;
  set("title",label(s).name);set("zone",label(s).zone);
  set("status",gaps?"Mean difference only":"Complete hourly pair");
  set("value",(num>0?"+":"")+(num/den).toFixed(4)+" °C");
  const x=a.filter(r=>r[1]&1).map(r=>r[2]),y=a.filter(r=>r[1]&2).map(r=>r[2]);
  const describe=z=>[z.length,...(gaps?["—","—","—"]:[(z.reduce((v,t)=>v+t,0)/(10*z.length)).toFixed(3),(Math.min(...z)/10).toFixed(1),(Math.max(...z)/10).toFixed(1)])];
  const u=describe(x),v=describe(y);
  el("statsTable").innerHTML=`<table><thead><tr><th>Measure</th><th>${old}</th><th>${newer}</th></tr></thead><tbody>${["Scheduled","Mean °C","Min °C","Max °C"].map((m,i)=>`<tr><td>${m}</td><td>${u[i]}</td><td>${v[i]}</td></tr>`).join("")}</tbody></table>`;
  set("note",gaps?`${gaps} missing shared readings cancel in the difference. Dates marked * have incomplete coverage.`:(Math.min(...x)<0)!==(Math.min(...y)<0)?"Only one edition has a sampled minimum below 0 °C. This switch disappears in the direct ECCC series. See Coverage.":"Both windows have all scheduled observations.");
  const points=a.map(r=>r[2]).filter(t=>t!==null),lo=Math.floor(Math.min(...points)/10)-1,hi=Math.ceil(Math.max(...points)/10)+1;
  const X=i=>58+i*502/(a.length-1),Y=t=>20+147*(hi-t)/(hi-lo);
  let svg=`<svg viewBox="0 0 580 207" role="img" aria-label="Hourly Celsius readings, ${d}">`;
  for(const val of [hi,(lo+hi)/2,lo]){
    svg+=`<path d="M52 ${Y(val)} H570" stroke="var(--line)"/><text x="43" y="${Y(val)+5}" text-anchor="end" fill="var(--muted)" font-size="15">${val}°</text>`;
  }
  a.forEach(([k,b,t],i)=>{
    const x=X(i),y=t===null?167:Y(t/10),color=t===null?"line":b===1?"gone":b===2?"added":"fill";
    if(i&&t!==null&&a[i-1][2]!==null)svg+=`<path d="M${X(i-1)} ${Y(a[i-1][2]/10)} L${x} ${y}" stroke="var(--fill)" stroke-width="2"/>`;
    svg+=`<circle cx="${x}" cy="${y}" r="${b===3?4.3:7}" fill="var(--${color})"><title>${time(d,k)} · ${temp(t)} · ${cls[b]}</title></circle>`;
    if(i===0||i===a.length-1||i===Math.floor(a.length/2))svg+=`<text x="${x}" y="195" text-anchor="${i===0?"start":i===a.length-1?"end":"middle"}" fill="var(--muted)" font-size="15">${short(time(d,k))}</text>`;
  });
  el("plot").innerHTML=svg+"</svg>";
  set("hours","UTC · "+d+" local date · "+(a.length-gaps)+" of "+a.length+" union readings available");
  set("edge",a.filter(r=>r[1]!==3).map(([k,b,t])=>`${b===1?"Removed":"Added"} ${short(time(d,k))} UTC (${temp(t)})`).join(" · "));
  for (const b of el("examples").children)b.setAttribute("aria-pressed",presets[b.dataset.i].join()===[s,d].join());
}
function audit(){
  const rows=stations.filter(r=>r.step_h===+el("step").value).sort((a,b)=>b.eligible-a.eligible);
  const total=k=>rows.reduce((v,r)=>v+r[k],0);
  set("sum",`${fmt(total("eligible"))} of ${fmt(total("candidates"))} station-date revisions complete · ${rows.filter(r=>r.eligible).length} contributing stations · ${fmt(total("changed_mean"))} changed means`);
  el("rows").innerHTML=rows.map(r=>`<tr class="${r.eligible?"":"dim"}"><td>${r.name.replace(/\*$/,"")}${r.assignment==="exact"?"":" *"}<i class="bar" style="width:${100*r.eligible/r.candidates}%"></i></td><td>${fmt(r.candidates)}</td><td>${fmt(r.eligible)}</td><td>${r.eligible?fmt(r.changed_mean):"—"}</td><td>${r.eligible?r.mae_c.toFixed(4):"—"}</td></tr>`).join("");
}
el("save").onclick=()=>{
  const [s,d,v,w,,,,points]=selection[el("date").selectedIndex];
  const csv=["station,local_date,old_release,new_release,utc,temperature_c,membership,source,license,modification",...points.map(([k,b,t])=>[s,d,v,w,time(d,k),t===null?"":(t/10).toFixed(1),cls[b],"Meteostat and NOAA ISD Lite","https://creativecommons.org/licenses/by/4.0/","subset rescaled and paired by Civil Day Atlas"].join(","))].join("\r\n")+"\r\n";
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  a.download=`station-${s}-${d}-${w}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1200);
};
el("station").onchange=()=>list(el("station").value);
el("date").onchange=paint;
for(const b of el("examples").children)b.onclick=()=>list(...presets[b.dataset.i]);
for(const [id,n] of [["next",1],["prev",-1]])el(id).onclick=()=>{el("date").selectedIndex+=n;paint()};
el("step").onchange=audit;
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
list(...presets[0]);audit();
