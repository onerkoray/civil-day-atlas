"use strict";
const db=__EVIDENCE__,el=id=>document.getElementById(id),text=(id,x)=>el(id).textContent=x;
const fmt=n=>n.toLocaleString("en-US"),pct=x=>x==null?"—":(x*100).toFixed(1)+"%",deg=x=>x==null?"—":x.toFixed(4)+" °C";
let tab;
const value=id=>el(id).value;
function chart(rows){
  el("chart").innerHTML=rows.map(([s,x,highlight])=>`<div class="line ${highlight?"chosen":""}"><span>${s}</span><i><b style="width:${100*x}%"></b></i><code>${pct(x)}</code></div>`).join("");
}
function stats(rows){el("numbers").innerHTML=rows.map(([s,x])=>`<div><strong>${x}</strong>${s}</div>`).join("")}
function aside(subject,heading,rows,note){
  text("side",subject);text("subject",heading);text("limit",note);
  el("callout").innerHTML=rows.map(([s,x])=>`<div class="pair"><span>${s}</span><b>${x}</b></div>`).join("");
}
function table(title,headers,rows,foot){
  text("tableName",title);
  el("head").innerHTML="<tr>"+headers.map(s=>"<th>"+s+"</th>").join("")+"</tr>";
  el("rows").replaceChildren();
  for(const row of rows){
    const tr=document.createElement("tr");
    for(const v of row){const td=document.createElement("td");td.textContent=v;tr.append(td)}
    el("rows").append(tr);
  }
  text("foot",foot);
}
