const units={precip:"mm",solar:"Wh/m²",pressure:"hPa"};
const sources={power:"NASA POWER",era5:"ERA5"};
const measures=[["precip","Precipitation"],["solar","Shortwave energy"],["pressure","Surface pressure"]];
const options={wet:[100,10,50,200,500,1000,2000].map(n=>[n,n/100+" mm"+(n===100?" · primary":"")]),metrics:measures,clock:[["timing","ERA5 end labels"],["resolution","POWER precision"]],edge:[measures[1],measures[0],measures[2]]};
const num=(v,n=2)=>Number(v).toFixed(n),sum=(a,k)=>a.reduce((x,r)=>x+r[k],0);
function marks(rows){
 el("chart").innerHTML=rows.map(([label,n,c])=>'<div class="dotrow"><span>'+label+'</span><div class="dots '+c+'">'+(n?'<i></i>'.repeat(n):'<small>None</small>')+'</div><b>'+n+'</b></div>').join('');
}
function paint(){
 const cohort=value("group"),mode=value("mode"),subset=k=>db[k].filter(r=>r.cohort===cohort);
 el("groupLabel").hidden=tab==="edge";el("filter").hidden=true;
 const sample=cohort==="linked"?"Study 06 sites":"Additional sites";
 const resolution=subset("resolution")[0];
 text("context",sample+" · full-hour boundaries");
 if(tab==="wet"){
  const t=subset("sweep").find(r=>r.cut_centi===+mode);
  text("question","Do the products flag the same days?");text("choose","Wet-day threshold");
  stats([["Paired dates",fmt(t.n)],["Flagged by either",t.either_n],["Flagged by both",t.joint]]);
  marks([["POWER only",t.power_n-t.joint,""],["ERA5 only",t.era5_n-t.joint,"era"],["Both",t.joint,"joint"]]);
  text("caption","Each mark is one location-date. A flag means the date crosses the threshold when the time zone edition changes. The two weather products can flag different dates.");
  aside(t.role+" threshold","At least "+t.cut_centi/100+" mm",[["NASA POWER",t.power_n],["ERA5 via Open-Meteo",t.era5_n],["Same direction",t.same_direction],["Opposite directions",t.opposite]],"Only whole-hour windows are included. A shared flag requires the same location and date. A zero overlap does not establish which product is more accurate.");
  const data=subset("crossings").filter(r=>r.cut_centi===+mode),pair=(a,b)=>num(a)+" → "+num(b);
  text("tableTitle",data.length+" flagged location-dates");
  table("Threshold crossings",["Date","Time zone","POWER · mm","ERA5 · mm","Flagged by"],data.map(r=>[r.day,r.zone,pair(r.power_old,r.power_new),pair(r.era5_old,r.era5_new),r.power_move&&r.era5_move?"Both":r.power_move?"POWER":"ERA5"]),"Early → 2026f. Teal cells cross into the wet category. Amber cells leave it. The 1 mm threshold was specified before the full comparison. The six alternatives are exploratory.");
  data.forEach((r,i)=>[r.power_move,r.era5_move].forEach((v,j)=>{if(v)el("rows").children[i].children[j+2].className=v>0?"up":"down"}));
 }else if(tab==="metrics"){
  let all=subset("summary").filter(r=>r.metric===mode);
  const take=(p,a)=>all.find(r=>r.product===p&&r.aligned===a);
  const p=take("power",1),e=take("era5",1),a=take("power",0),b=take("era5",0);
  text("question","Which daily values change?");text("choose","Daily measure");
  stats([["Identical date sample",fmt(p.n)],["POWER changes",fmt(p.changed)],["ERA5 changes",fmt(e.changed)]]);
  chart([["NASA POWER",p.changed/p.n,false],["ERA5",e.changed/e.n,true]]);
  text("caption","Bars show the share of changed values on whole-hour boundaries. "+(mode==="pressure"?"Pressure is the mean of values selected by UTC labels. Products can differ in time support and elevation.":"Daily totals integrate complete hourly intervals. A zero change can occur with positive totals."));
  aside("Separate sample",fmt(a.n)+" partial-hour pairs",[["POWER estimate / certain",a.changed+" / "+a.definite],["ERA5 estimate / certain",b.changed+" / "+b.definite]],mode==="pressure"?"Labelled pressure samples are selected directly. No hourly total is divided.":"Estimates split hourly mass in proportion to duration. A change is certain only if every feasible allocation gives a nonzero difference.");
  const records=subset("by_site").filter(r=>r.metric===mode);
  text("tableTitle","Station coordinates · gridded products");
  table("Results by location",["Time zone","Product","Boundary","Pairs","Changed","Mean |Δ| · "+units[mode]],records.map(r=>[r.zone,sources[r.product],r.aligned?"Whole hour":"Partial hour",fmt(r.n),r.changed,num(r.mae,4)]),"The upper chart excludes partial hours. Both groups appear in this table. Gridded estimates need not match nearby instruments.");
 }else if(tab==="clock"){
  const t=subset("label_summary").find(r=>r.metric==="precip"),r=resolution;
  text("choose","Diagnostic");text("question",mode==="timing"?"What if an hour is mislabelled?":"What if hourly values are rounded?");
  if(mode==="timing"){
   stats([["Paired dates",fmt(t.n)],["Decision flips",t.decision_flips],["Wet-switch flips",t.wet_flips]]);
   chart([["Any change",t.decision_flips/t.n,false],["Direction",t.direction_flips/t.n,true],["Wet switch",t.wet_flips/t.n,false]]);
   text("caption","Share of dates whose result changes under a deliberately incorrect reading of ERA5 precipitation. Direction includes changes to or from zero.");
   aside("Time support","Where does 01:00 belong?",[["POWER accumulation","01:00–02:00"],["ERA5 accumulation","00:00–01:00"],["Mean gap",num(t.mean_gap,4)+" mm"]],"Times are UTC. The diagnostic incorrectly treats ERA5 as a starting label. The gap compares the resulting changes in daily totals.");
  }else{
   stats([["Paired dates",fmt(r.n)],["Raw disagreements",r.raw_disagreements],["After rounding",r.rounded_disagreements]]);
   chart([["POWER",r.power_native/r.n,false],["Rounded",r.power_rounded/r.n,true],["ERA5",r.era5_native/r.n,false]]);
   text("caption","Each bar shows the share of changed precipitation totals. The experiment rounds individual POWER hours to 0.1 mm, with ties upward.");
   aside("1 mm threshold","Wet-day switches",[["POWER",r.power_wet],["Rounded POWER",r.rounded_wet],["ERA5",r.era5_wet]],"Disagreements concern whether the total changed at all. Rounding does not align model inputs, grid cells or retrieval methods.");
  }
  text("tableTitle","Both samples · whole hours");
  table("Precipitation diagnostics",["Sample","Pairs","Label flips","Raw disagreements","Rounded disagreements"],db.resolution.map(x=>[x.cohort,fmt(x.n),db.label_summary.find(y=>y.metric==="precip"&&y.cohort===x.cohort).decision_flips,x.raw_disagreements,x.rounded_disagreements]),"The first diagnostic compares two interpretations of ERA5. The other two compare POWER with ERA5.");
 }else{
  const rows=db.year_edges.filter(r=>r.metric===mode),p=rows.filter(r=>r.product==="power"),e=rows.filter(r=>r.product==="era5"),changed=a=>a.filter(r=>r.delta!==0).length;
  const apia=rows.filter(r=>r.site==="91759"&&r.day==="2011-12-31");
  text("context","Exploratory · excluded year edges");text("question","What happens at the year boundary?");text("choose","Daily measure");
  stats([["Extra pairs",p.length],["POWER changes",changed(p)],["ERA5 changes",changed(e)]]);
  chart([["NASA POWER",changed(p)/p.length,false],["ERA5",changed(e)/e.length,true]]);
  text("caption","Share with a changed daily value across 28 additional dates. The sampled day after Samoa’s date-line move uses entirely different UTC hours. The skipped date has no daily mean.");
  aside("Apia · 31 December 2011","After the date-line move",apia.map(r=>[sources[r.product],(r.delta>0?"+":"")+num(r.delta,3)+" "+units[mode]]),"The two editions start the same local date 25 hours apart. This extra sample stays separate from the main analysis.");
  text("tableTitle","All year edges · "+units[mode]);
  table("Change by location and date",["Date","Time zone","POWER Δ","ERA5 Δ","Boundary"],p.map((r,i)=>[r.day,r.zone,num(r.delta,4),num(e[i].delta,4),r.aligned?"Whole hour":"Partial hour"]),"Reference minus early value. Partial-hour totals use proportional allocation. The separate year_edges.csv file includes bounds.");
 }
}
function switchTab(name){
 tab=name;
 for(const b of el("tabs").children)b.setAttribute("aria-pressed",b.dataset.tab===tab);
 el("mode").replaceChildren(...options[name].map(([key,label])=>new Option(label,key)));
 paint();
}
for(const b of el("tabs").children)b.onclick=()=>switchTab(b.dataset.tab);
el("mode").onchange=paint;el("group").onchange=paint;
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
switchTab("wet");
