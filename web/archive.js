const options={
sampling:[[6,"Every six hours"],[3,"Every three hours"],[1,"Every hour"]],
history:[["all","All eligible identifiers"],["unflagged","Exclude flagged identifiers"]],
early:[[0,"All years · 2002–2019"],...db.yearly.map(r=>[r.year,String(r.year)])],
sources:[["all","All checks"],["flags","Disagreements"]]};
const clock=h=>String(h).padStart(2,"0")+":00 UTC";
let selected=null;
function paint(){
 const mode=value("mode");

 el("filter").hidden=true;
 if(tab==="sampling"){
  const rows=db.timing.filter(r=>r.step_h===+mode);
  const best=rows.find(r=>r.origin_h===selected)||rows.reduce((a,b)=>a.changed>b.changed?a:b);
  text("context","Matched dates · 2010–2019");
  text("question","Does the starting hour hide the change?");
  text("choose","Sampling interval");
  stats([["Same complete pairs",fmt(best.n)],["Grid changed",fmt(best.grids)],["Changed at "+clock(best.origin_h),fmt(best.changed)]]);
  chart(rows.map(r=>[clock(r.origin_h),r.changed/r.n,r===best]));
  [...el("chart").children].forEach((entry,i)=>{
    const btn=document.createElement("button");
    btn.type="button";btn.className=entry.className;btn.setAttribute("aria-pressed",rows[i]===best);
    btn.innerHTML=entry.innerHTML;
    btn.onclick=()=>{selected=rows[i].origin_h;paint();el("chart").children[i].focus({preventScroll:true})};
    entry.replaceWith(btn);
  });
  text("caption","Select a starting hour to inspect the stations. Bars show the share of changed means. Every start time uses the same dates and hourly readings. A different start time selects a different subset of those readings.");
  aside("Selected start",clock(best.origin_h),[["Different sample times",fmt(best.grids)],["Different means",fmt(best.changed)],["Mean absolute change",deg(best.mae_c)]],
  "The comparison uses the last edition labelled two years before the target year and the 2026f reference. Selection favors stations with complete coverage.");
  text("tableTitle","Contributing stations · "+clock(best.origin_h));
  table("Where do the changes occur?",["Time zone","Complete","Grid changed","Mean changed","Mean |Δ|"],db.phase.filter(r=>r.step_h===+mode&&r.origin_h===best.origin_h).map(r=>[r.zone,fmt(r.n),fmt(r.grids),fmt(r.changed),deg(r.mae_c)]),"Rows include only stations with complete hourly pairs. The weather table records every station-year, including those with no complete pairs.");
 }else if(tab==="history"){
  const a=db.diagnostics.find(r=>r.sample===mode);
  const list=db.paths.filter(r=>mode==="all"||!db.risk.some(q=>q.zone===r.zone));
  text("context","1970–1999 · fixed historical cohort");text("question","What disappears between the endpoints?");text("choose","Compiler sensitivity");
  stats([["Stable identifiers",fmt(a.identifiers)],["Dates ever revised",fmt(a.ever)],["Back to initial window",fmt(a.returned)]]);
  chart(list.slice(0,6).map(r=>[r.zone,r.ever/10957,r.returned>0]));
  text("caption","Most affected identifiers. Each bar is a share of the 10,957 dates in the study period. Teal marks identifiers with at least one return to the initial window.");
  aside("Full path","Across 218 edition steps",[["Changes with repeats",fmt(a.changes)],["Endpoint differences",fmt(a.endpoint)],["Returns among revised",pct(a.returned/a.ever)]],
  "Nine identifiers had at least one discrepant time probe across compilation methods. Six belong to this fixed cohort. The exclusion removes their entire histories.");
  text("tableTitle","Revised identifiers · "+list.length);
  table("Changes by identifier",["Time zone","Ever revised","Endpoint","Returned","All changes"],list.map(r=>[r.zone,fmt(r.ever),fmt(r.endpoint),fmt(r.returned),fmt(r.changes)]),"A date that returns to the initial UTC window can disappear from a first-versus-last comparison.");
 }else if(tab==="early"){
  const rows=db.yearly.filter(r=>+mode===0||r.year===+mode);
  const sum=k=>rows.reduce((n,r)=>n+r[k],0);
  text("context","2002–2019 · reference edition 2026f");text("question","How often do the windows disagree?");text("choose","Reference year");
  stats([["Identifier-dates",fmt(sum("tested"))],["Early differences",fmt(sum("early_diff"))],["Later differences",fmt(sum("late_diff"))]]);
  const x=sum("early_diff"),y=sum("late_diff"),b=sum("persistent");
  chart([["Early only",(x-b)/x,true],["Both editions",b/x,false]]);
  text("caption","Bars partition the early differences. The early and later editions use year labels two years before and after each reference year. The table lists each edition pair.");
  aside("Compared with 2026f","Window disagreements",[["Early share",pct(x/sum("tested"))],["Later share",pct(y/sum("tested"))],["New in later edition",fmt(y-b)]],
  "Cohorts vary by year. A later match is agreement with a database edition. The study does not establish historical correctness.");
  text("tableTitle","Matched identifiers within each year");
  table("Earlier and later rules",["Year","Edition pair","Identifiers","Early only","Both","Later only"],rows.map(r=>[r.year,r.early+" / "+r.late,r.identifiers,fmt(r.resolved),fmt(r.persistent),fmt(r.introduced)]),"The common sample requires a listed identifier in all three releases and complete calendar coverage.");
 }else{
  const rows=db.evidence.filter(r=>mode==="all"||!r.agrees),hits=db.evidence.filter(r=>r.agrees).length;
  text("context","External documents · purposive checks");text("question","Do published claims agree with 2026f?");text("choose","Table filter");
  stats([["Claims",db.evidence.length],["Agree",hits],["Disagree",db.evidence.length-hits]]);
  chart([["Agreement",hits/db.evidence.length,true],["Disagreement",1-hits/db.evidence.length,false]]);
  text("caption","These checks compare changes in UTC offset at noon UTC on two selected dates. Several documents describe planned changes. This small set cannot estimate the accuracy of a time zone database.");
  aside("Two open differences","Khartoum and Cancún",[["Khartoum · 10–12 Nov 2017","−60 vs 0 min"],["Cancún · 4–6 Apr 2015","+60 vs 0 min"]],"The first value represents a published claim. The second comes from 2026f. The earlier November interval for Khartoum is tested separately.");
  text("tableTitle","External documents · "+rows.length+" checks");
  table("Evidence register",["Time zone","First date","Second date","Claim (min)","2026f (min)","Source","Result"],rows.map(r=>[r.zone,r.start_date,r.end_date,r.expected_min,r.observed_min,r.publisher,r.agrees?"Agree":"Disagree"]),"Source links open the publisher’s website. The offline register preserves each citation and numerical comparison.");
  rows.forEach((r,i)=>{const tr=el("rows").children[i],a=document.createElement("a");a.href=r.url;a.textContent=r.publisher;a.rel="noreferrer";a.target="_blank";tr.children[5].replaceChildren(a);if(!r.agrees)tr.className="flag"});
 }
}
function switchTab(name){
 tab=name;selected=null;
 for(const b of el("tabs").children)b.setAttribute("aria-pressed",b.dataset.tab===name);
 el("mode").replaceChildren(...options[name].map(([key,label])=>new Option(label,key)));
 paint();
}
for(const b of el("tabs").children)b.onclick=()=>switchTab(b.dataset.tab);
el("mode").onchange=()=>{selected=null;paint()};
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
switchTab("sampling");
