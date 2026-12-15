const options={transfer:[["dates","Each date equally"],["zones","Each zone equally"]],influence:[["omit","Omit one zone"],["hours","Hours replaced"]],events:[[100,"1 mm · primary"],[50,"0.5 mm"],[200,"2 mm"],[500,"5 mm"],[1000,"10 mm"]],clock:[["precision","Round POWER hours"],["labels","Shift ERA5 labels"]],replay:[["calendar","Time zone calculation"],["rain","Precipitation replay"]]};
const rate=x=>(100*x).toFixed(3)+"%",mm=x=>(x/100).toFixed(2),sum=(rs,k)=>rs.reduce((v,r)=>v+r[k],0);
function bars(data,limit,ref){
 const width=v=>100*v/limit+"%";
 el("chart").innerHTML=data.map(([name,v,col])=>'<div class="measure"><span>'+name+'</span><div class="track"><span class="'+col+'" style="width:'+width(v)+'"></span>'+(ref?'<span class="ref" style="left:'+width(ref.low)+';width:'+width(ref.high-ref.low)+'"></span><span class="mark" style="left:'+width(ref.estimate)+'"></span>':'')+'</div><code>'+rate(v)+'</code></div>').join('')+'<div class="axis"><span>0%</span><span>'+(100*limit).toFixed(1)+'%</span></div>';
}
const save=document.createElement('button');save.textContent='Export CSV';save.id='saveCSV';el('filter').after(save);el('filter').hidden=true;
const p=db.pooled[0],a=db.audit[0],u=db.attribution[0];
function render(){
 const mode=value('mode');
 text("context","Study 09 · 2002–2019");
 const settings=(q,c,t)=>{text('question',q);text('choose',c);text('tableTitle',t)};
 if(tab==="transfer"){
  const eq=mode==="zones",e=eq?p.equal_era:p.era_wet/p.dates,n=eq?p.equal_power:p.power_wet/p.dates;
  settings("How often does wet-day status change?","Weighting","42 identifiers · all eligible years");
  stats([["Test dates",fmt(p.dates)],["ERA5",rate(e)],["NASA POWER",rate(n)]]);
  bars([["Study 08 · ERA5",a.estimate,""],["New · ERA5",e,""],["New · POWER",n,"green"]],.021,a);
  text("caption","Amber marks the original 95% design interval. The vertical line marks its estimate. "+(eq?"Each new zone counts once.":"Each new date counts once."));
  aside("Transfer check","ERA5 · 1 mm",[["Study 08",rate(a.estimate)],["Lower limit",rate(a.low)],["Upper limit",rate(a.high)],["New rate",e>=a.low&&e<=a.high?"Inside":"Outside"]],"The old interval describes a different target. It is not a prediction interval. Equal weighting of dates was specified in advance.");
  table("Results by time zone",["Time zone","Years","Dates","ERA5 flags","POWER flags","Both","Either"],db.by_zone.map(r=>[r.zone,r.years,r.dates,r.era_wet,r.power_wet,r.joint,r.either]),"A flag means the calendar change moved a date across 1 mm. The products can use different grid cells.");
 }else if(tab==="influence"){
  const t=db.deletions.slice().sort((x,y)=>x.era_rate-y.era_rate),inside=x=>x.era_rate>=a.low&&x.era_rate<=a.high;
  if(mode==="omit"){
   settings("How much does one zone matter?","Diagnostic","Recalculate after excluding each identifier");
   stats([["Omissions",t.length],["Inside interval",t.filter(inside).length],["Outside",t.filter(x=>!inside(x)).length]]);
   bars([["Full sample",p.era_wet/p.dates,""],["Omit Casey",t.find(r=>r.zone==="Antarctica/Casey").era_rate,"green"],["Highest",t.at(-1).era_rate,""]],.02,a);
   text("caption","Only omitting Antarctica/Casey moves the new ERA5 rate inside the original interval. All 42 zones remain in the primary analysis.");
   aside("Influential identifier","Antarctica/Casey",[["Eligible dates","1,335"],["ERA5 flags","56"],["POWER flags","82"]],"Removing a location changes the target. Its influence does not imply an error.");
   table("Leave one zone out",["Omitted zone","ERA5","POWER","Overlap","ERA5 vs interval"],t.map(x=>[x.zone,rate(x.era_rate),rate(x.power_rate),rate(x.overlap),inside(x)?"Inside":"Outside"]),"Rates use remaining dates. Overlap uses the remaining union of flagged dates.");
  }else{
   settings("How many hours are replaced?","Diagnostic","Outgoing and incoming hours");
   const g=db.shift_rates.filter(x=>x.sample==="holdout"&&x.lost===x.gained);
   stats(g.map(x=>[x.lost+" out / "+x.gained+" in",fmt(x.dates)]));
   bars(g.map(x=>[x.lost+" replaced",x.era_wet/x.dates,x.lost===3?"green":""]),.05,null);
   text("caption","ERA5 switch rates on dates with equal numbers of incoming and outgoing hours. The three-hour group contains only Casey.");
   aside("Exploratory comparison","One hour replaced",[["Original dates","15,499"],["Held-out dates","10,042"]],"The large replacements are geographically concentrated. These groups cannot separate timing effects from location effects.");
   table("Window differences",["Sample","Out","In","Zones","Dates","ERA5 switches","Rate"],db.shift_rates.map(x=>[x.sample==="replay"?"Study 08":"New",x.lost,x.gained,x.zones,x.dates,x.era_wet,rate(x.era_wet/x.dates)]),"An identifier may appear in several rows. All rates here are unweighted.");
  }
 }else if(tab==="events"){
  const cut=+mode,r=db.sweep.find(x=>x.cut===cut),flip=(a,b)=>Number(b>=cut)-Number(a>=cut);
  const rows=db.events.filter(t=>flip(t.e0,t.e1)||flip(t.p0,t.p1));
  settings("Which dates do both products flag?","Threshold","Early edition → reference · mm");
  stats([["ERA5 flags",r.era_wet],["POWER flags",r.power_wet],["Overlap",rate(r.joint/r.either)]]);
  el("chart").innerHTML=[["ERA5 only",r.era_wet-r.joint,""],["POWER only",r.power_wet-r.joint,"p"],["Both",r.joint,"both"]].map(([k,v,c])=>'<div class="measure"><span>'+k+'</span><div class="marks '+c+'">'+(v?'<span></span>'.repeat(v):'None')+'</div><code>'+v+'</code></div>').join('');
  text("caption","Each mark is one location-date. Overlap divides shared flags by dates flagged by either product.");
  aside("Shared events",r.joint+" of "+r.either+" dates",[["Same direction",r.same_direction],["Opposite directions",r.opposite]],"The inclusive 1 mm cutoff is primary. Agreement cannot establish which product better measures precipitation.");
  table("All "+rows.length+" flagged dates",["Date","Time zone","ERA5","POWER","Flagged by"],rows.map(t=>[t.day,t.zone,mm(t.e0)+" → "+mm(t.e1),mm(t.p0)+" → "+mm(t.p1),flip(t.e0,t.e1)?flip(t.p0,t.p1)?"Both":"ERA5":"POWER"]),"Teal shows entry into the wet category. Amber shows exit.");
  rows.forEach((t,i)=>[flip(t.e0,t.e1),flip(t.p0,t.p1)].forEach((v,j)=>{if(v)el("rows").children[i].children[2+j].className=v>0?"up":"down"}));
 }else if(tab==="clock"){
  const q=mode==="precision";
  settings(q?"How much does rounding change?":"What if ERA5 hours start too late?","Intervention","Controlled comparisons");
  const counts=q?[["POWER",p.power_changes],["Rounded",p.rounded_changes],["ERA5",p.era_changes]]:[["Correct labels",p.era_wet],["Shifted",u.shifted_wet],["Flag flips",u.wet_flips]];
  stats(counts.map(([k,n])=>[k,fmt(n)]));
  bars(counts.map(([k,n],i)=>[k,n/p.dates,i===1?"green":""]),q?.7:.03,null);
  text("caption",q?"Share with any change to rain totals. POWER is rounded to 0.1 mm per hour before aggregation.":"Wet-switch rates and the fraction of dates whose flag changes if end labels are read as starts.");
  aside(q?"Product contrast":"Timing sensitivity",q?"Any change disagreement":"Changed decisions",q?[["Original",fmt(p.raw_disagreements)],["After rounding",fmt(p.rounded_disagreements)]]:[["Any change",fmt(u.any_flips)],["Wet switch",fmt(u.wet_flips)]],q?"The remaining gap can reflect spatial support, model inputs and processing.":"ERA5 via Open-Meteo assigns precipitation to the preceding hour. POWER uses the starting hour.");
  table("Diagnostics by location",["Time zone","Dates","Original disagreements","After rounding","Label flips"],db.by_zone.map(x=>[x.zone,x.dates,x.raw_disagreements,x.rounded_disagreements,x.label_flips]),"Disagreement concerns any change to totals. Label flips refer to switches at 1 mm.");
 }else{
  const calendar=mode==="calendar",d=db.calendar;
  settings(calendar?"Which UTC hours belong to a date?":"Do the study 08 totals reproduce?","Evidence","Numerical verification");
  stats(calendar?[["Dates",fmt(sum(d,"dates"))],["Editions",d.length+1],["Differences","0"]]:[["Dates",fmt(a.dates)],["Matched",fmt(a.matched)],["Weighted rate",rate(a.estimate)]]);
  chart(calendar?[["ZoneInfo",1,false],["Linux libc",1,true]]:[["Daily totals",1,false],["Wet flags",1,true]]);
  text("caption",calendar?"Agreement with the archived schedules at checked instants in both editions. The checks share IANA rules.":"Daily totals are compared in integer hundredths of a millimetre.");
  aside("Scope",calendar?"UTC to local date":"Same sources, new code",calendar?[["ZoneInfo checks",fmt(sum(d,"probes"))],["libc checks",fmt(576*sum(d,"dates"))]]:[["Survey dates",fmt(a.matched)],["New dates",fmt(p.dates)]],calendar?"The Linux check was run for this release. Software agreement cannot confirm historical clock use.":"The replay checks arithmetic. The transfer check uses other locations.");
  if(calendar)table("Time zone checks",["Early edition","Zones","Dates","ZoneInfo checks"],d.map(x=>[x.edition,x.zones,x.dates,x.probes]),"Each early edition is compared with 2026f. Each date is tested across a 72-hour search window.");
  else table("Empirical expectations",["Check","Observed","Criterion","Result"],db.scorecard.map(x=>[({transfer:"New ERA5 rate",native:"POWER minus ERA5",rounded:"Rounded minus ERA5",overlap:"Event overlap"})[x.test],rate(x.observed),x.test==="transfer"?"Inside earlier interval":x.test==="overlap"?"Below 50%":"Positive",x.met?"Met":"Not met"]),"The two differences concern rates of change in rain totals. The missed expectation remains in the results.");
 }
}
function switchTab(t){
 tab=t;for(const b of el("tabs").children)b.setAttribute("aria-pressed",b.dataset.tab===t);
 el("mode").replaceChildren(...options[t].map(([k,v])=>new Option(v,k)));render();
}
for(const b of el("tabs").children)b.onclick=()=>switchTab(b.dataset.tab);
el("mode").onchange=render;
save.onclick=()=>{
 const csv=[el('head').firstElementChild,...el('rows').children].map(r=>[...r.children].map(td=>'"'+td.textContent.replaceAll('"','""')+'"').join(',')).join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv+'\r\n'],{type:"text/csv;charset=utf-8"}));a.download="civil-day-"+tab+"-"+value("mode")+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
switchTab("transfer");
