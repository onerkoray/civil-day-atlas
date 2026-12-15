const choices={
 survey:[["wet","Wet-day switch · 1 mm"],["changed","Any rain total change"],["duration","Duration · known control"]],
 scope:[["all","Both periods"],["early","2002–2009"],["late","2010–2019"]],
 blocks:[["linked_wet","Linked · wet-day switch"],["extension_wet","Additional · wet-day switch"],["linked_changed","Linked · total change"],["extension_changed","Additional · total change"]],
 test:[["n","All samples"],["hit","Intervals covering the truth"],["miss","Intervals missing the truth"]]
};
const rate=(p,k=2)=>(100*p).toFixed(k)+"%",gap=x=>(100*x).toFixed(2),sum=(r,k)=>r.reduce((a,x)=>a+x[k],0);
const methods={week:"7 days",month30:"30 days",site:"Location",near:"1,500 km",wide:"3,000 km"};
function ranges(items,ref,units){
 const v=items.flatMap(r=>r.slice(1));if(ref!==null)v.push(ref);
 const min=Math.min(...v),max=Math.max(...v),pad=(max-min)*.08,lo=min-pad,hi=max+pad;
 const x=t=>100*(t-lo)/(hi-lo)+"%";
 const show=t=>gap(t)+units;
 el("chart").innerHTML=items.map(([label,a,b,c])=>'<div class="ci"><span>'+label+'</span><div class="rail">'+(ref===null?'':'<span class="ref" style="left:'+x(ref)+'"></span>')+'<span class="band" style="left:'+x(a)+';width:'+x(b-a+lo)+'"></span><span class="dot" style="left:'+x(c)+'"></span></div><code>'+show(c)+'</code></div>').join('')+'<div class="axis"><span>'+show(lo)+'</span><span>'+show(hi)+'</span></div>';
}
function paint(){
 const mode=value("mode");
 el("filter").hidden=true;
 if(tab==="survey"){
  const r=db.estimates.find(x=>x.metric===mode);
  text("context","Study 08 · 17 strata · 73 sampled zones");
  text("question",mode==="wet"?"How often does a day cross 1 mm?":mode==="changed"?"How often does the rain total change?":"How often does day length change?");
  text("choose","Outcome");
  stats([["Observed events",fmt(r.sample_events)],["Weighted rate",rate(r.estimate)],["Standard error",gap(r.se)+" pp"]]);
  ranges([["Design · 95%",r.low,r.high,r.estimate],["Bootstrap",r.boot_low,r.boot_high,r.estimate],["Unweighted",r.raw,r.raw,r.raw],["Ratio",r.ratio,r.ratio,r.ratio]],r.census,"%");
  text("caption","Blue spans show the approximate 95% design interval and the central 95% of 9,999 rescaled draws. The last two dots use different denominators."+(r.census===null?"":" Amber marks the exact census rate of "+rate(r.census,3)+"."));
  aside("Known denominator",fmt(r.frame_dates)+" eligible dates",[["Dates sampled",fmt(r.sample_dates)],["95% design interval",rate(r.low)+" – "+rate(r.high)],["Bootstrap range",rate(r.boot_low)+" – "+rate(r.boot_high)]],"Each sampled zone-year contributes all its eligible dates. The estimate weights event counts by inverse selection probability. pp means percentage points.");
  const a=db.components.filter(x=>x.metric===mode);
  text("tableTitle","IANA prefix · early 2002–2009 · late 2010–2019");
  table("Contributions by stratum",["Stratum","Zone-years","Drawn","Probability","Events","Weighted events"],a.map(x=>[x.stratum,x.population,x.draws,rate(x.draws/x.population,1),x.sample_events,x.estimated_total.toFixed(2)]),"The weighted event total is divided by the known number of eligible dates. The separate ratio estimate uses an estimated date total. Zero observed events in a sampled stratum can understate uncertainty.");
 }else if(tab==="scope"){
  const d=db.scope.filter(x=>mode==="all"||x.stratum.endsWith(mode)),total=k=>sum(d,k);
  text("context","Study 06 calendar · early edition versus 2026f");text("question","Which dates enter the frame?");text("choose","Period");
  stats([["Revised dates",fmt(total("revised"))],["Eligible",fmt(total("eligible"))],["Sampled",fmt(total("observed"))]]);
  const bars=[["Revised",total("revised")],["Whole hours",total("whole")],["Matched",total("eligible")],["Sampled",total("observed")]];
  chart(bars.map(([l,n],i)=>[l,n/total("revised"),i===3]));
  text("caption","Share of revised dates remaining after each filter. Locations are selected by exact catalogue identifier. Prefixes describe time zone names.");
  aside("Excluded dates","How the frame narrows",[["Year edges",fmt(total("edges"))],["Empty dates",fmt(total("skipped"))],["Partial hours",fmt(total("fractional"))],["No matching site",fmt(total("whole")-total("eligible"))]],"The previous study chose locations deliberately. Its counts below refer to matching zone-dates. Coordinates can differ.");
  text("tableTitle","Counts of dates by prefix and period");
  table("Calendar coverage",["Stratum","Revised","Whole hours","Matched","Study 08","Study 07"],d.map(x=>[x.stratum,...["revised","whole","eligible","observed","previous"].map(k=>fmt(x[k]))]),"Rows with no eligible dates contribute nothing to the sample. The two studies may overlap.");
 }else if(tab==="blocks"){
  const [cohort,metric]=mode.split("_"),a=Object.keys(methods).map(m=>db.sensitivity.find(r=>r.cohort===cohort&&r.metric===metric&&r.method===m)),r=a[2];
  text("context","Study 07 only · paired contrasts");text("question","How much does grouping matter?");text("choose","Sample and outcome");
  stats([["Paired dates",fmt(r.dates)],["POWER",fmt(r.power)],["ERA5",fmt(r.era5)]]);
  ranges(a.map(r=>[methods[r.method],r.boot_low,r.boot_high,r.gap]),0,"");
  text("caption","POWER minus ERA5 in percentage points. Each span contains the middle 95% of paired block resamples. Amber marks zero.");
  aside("Location resampling",gap(r.gap)+" percentage points",[["Locations",r.blocks],["Lower",gap(r.boot_low)+" pp"],["Upper",gap(r.boot_high)+" pp"]],"These ranges measure sensitivity within the selected sample. Very few spatial groups remain at 3,000 km.");
  text("tableTitle","9,999 resamples per row · percentage points");
  table("Paired block sensitivity",["Grouping","Blocks","2.5%","97.5%","Drop one · min","Drop one · max"],a.map(r=>[methods[r.method],r.blocks,...[r.boot_low,r.boot_high,r.min_drop,r.max_drop].map(gap)]),"Time blocks stay within a location. Spatial links form connected groups. Two locations in the same group may be farther apart than the link threshold.");
 }else{
  const r=db.validation[0],a=db.bins,counts=a.map(x=>mode==="n"?x.n:mode==="hit"?x.hit:x.n-x.hit);
  text("context","Calendar duration · repeated sampling");text("question","Does the interval cover a known rate?");text("choose","Histogram");
  stats([["Exact rate",rate(r.truth,3)],["Mean estimate",rate(r.mean_rate,3)],["Coverage",rate(r.coverage)]]);
  const lo=a[0].bin,hi=a.at(-1).bin;
  el("chart").innerHTML='<div class="hist">'+Array.from({length:hi-lo+1},(_,i)=>{const j=a.findIndex(x=>x.bin===lo+i),n=counts[j]||0;return '<span title="'+rate((lo+i)/2000)+' · '+n+' samples" class="'+(lo+i===Math.floor(r.truth*2000)?'truth':'')+'" style="height:'+100*n/Math.max(...counts)+'%"></span>'}).join('')+'</div><div class="ticks"><span>'+rate(lo/2000)+'</span><span>'+rate((hi+1)/2000)+'</span></div>';
  text("caption","Distribution of "+fmt(counts.reduce((a,b)=>a+b,0))+" sample estimates. Bins are 0.05 percentage points wide. Teal locates the known rate when the bin has observations.");
  aside("Repeated sampling","4,999 fresh draws",[["Known events",861],["Covered",fmt(Math.round(r.coverage*r.repetitions))],["Missed",fmt(Math.round((1-r.coverage)*r.repetitions))]],"The calendar outcome is known across the frame. This check cannot verify the accuracy of the precipitation model.");
  text("tableTitle","Separate diagnostic · ERA5 · within sampled zone-years");
  table("Rain changes on nearby dates",["Lag","Date pairs","Both totals changed","Opposite shifts","Both crossed 1 mm"],db.lag_pairs.map(x=>[x.lag+" days",fmt(x.pairs),fmt(x.joint_changes),fmt(x.opposite),x.joint_switches]),"Only pairs separated by the exact number of calendar days are counted. Counts are unweighted. Shared boundary hours can move rain from one date to another.");
 }
}
function show(name){
 tab=name;for(const b of el("tabs").children)b.setAttribute("aria-pressed",b.dataset.tab===name);
 el("mode").replaceChildren(...choices[name].map(([k,l])=>new Option(l,k)));paint();
}
for(const b of el("tabs").children)b.onclick=()=>show(b.dataset.tab);
el("mode").onchange=paint;
el("theme").onclick=()=>{let d=document.documentElement.dataset;d.theme=d.theme==="light"?"dark":"light"};
show("survey");
