const rules={native:"As reported",half_away:"Ties away from 0",half_even:"Ties to even",half_upward:"Ties toward +∞"};
const designs={original:"Original 25",historical:"Added 22",expanded:"Combined 47",substitution:"Replace 5 feeds"};
const modes={precision:rules,history:designs,regions:{station:"Equal station weight",pooled:"Equal date weight"}};
function paint(){
  const mode=value("mode");
  el("filter").hidden=tab==="precision";
  if(tab==="precision"){
    text("context","Canada · 1972–1979 target period");
    text("question","Do the two archives agree on the change?");
    text("choose","Precision of the Canadian series");
    const m=db.modes.find(r=>r.mode===mode);
    stats([["Matched comparisons",fmt(m.n)],["Identical mean changes",fmt(m.agree)],["Disagree on whether mean changed",fmt(m.flips)]]);
    chart(Object.entries(rules).map(([k,label])=>[label,db.modes.find(x=>x.mode===k).agree/m.n,k===mode]));
    text("caption","Each bar shows the share of identical changes in the daily mean. The original series reports only whole degrees at the 54,554 matched hours. Rounding the ECCC series is an experimental intervention.");
    const c=db.cases.find(r=>r.mode===mode),v=x=>x/10+" °C";
    aside("Inuvik · 17 September 1979","Does the minimum cross zero?",[
      ["Releases","2022f → 2022g"],["Original series",v(c.prior_old)+" → "+v(c.prior_new)],
      ["Selected ECCC series",v(c.old_min_tenths)+" → "+v(c.new_min_tenths)]],
      c.new_min_tenths<0?"Both ECCC minima remain below zero. The original classification depends on reporting precision.":"With this rounding rule the minimum reaches zero. The direct unrounded minimum remains below zero.");
    text("tableTitle","Matched sites · selected rule");
    table("Agreement by station",["Station","Joint pairs","Exact matches","Disagreements¹","Mean gap"],
      db.precision.filter(x=>x.mode===mode).map(r=>[db.stations.find(x=>x.site===r.site).name,r.joint,r.equal_contrast,r.switches,deg(r.mean_gap_c)]),
      "¹ Disagreements about whether the mean changes at all. The mean gap is the average absolute distance between the two release differences. Shared station records are not independent sensors.");
    return;
  }
  const region=tab==="regions",key=region?"shift":mode,t=db.totals.find(r=>r.design===key);
  const records=db.stations.filter(r=>r.design===key);
  const rs=db.regions.filter(r=>r.design===key);
  if(region){
    text("context","2024 · controlled shift · observed temperatures");
    text("question","What if a day started one hour later?");
    text("choose","Weight within each region");
    stats([["Contributing stations",t.contributing+" / 48"],["Complete windows",fmt(t.n)],["Equal-region share",pct(rs.reduce((v,r)=>v+r[mode+"_share"],0)/6)]]);
    chart(rs.map(r=>[r.region,r[mode+"_share"],false]));
    text("caption","Bars show the share of changed daily means. Each ordinary local date is shifted forward by one UTC hour. This is a hypothetical comparison with real readings.");
    const vals=db.sensitivity.filter(r=>r.design==="shift").map(r=>r.share);
    aside("Coverage check","Equal station weights",[["All six regions",pct(t.balanced_share)],["Omit one region",pct(Math.min(...vals))+" – "+pct(Math.max(...vals))],["Mean absolute difference",deg(t.balanced_mae_c)]],
    "This sensitivity check always gives equal weight to regions and then to contributing stations within them. The site selection is concentrated around airports.");
  }else{
    text("context","Historical revisions · complete hourly observations");
    text("question","Which stations drive the result?");
    text("choose","Historical sample");
    stats([["Stations contributing",t.contributing+" / "+t.sites],["Eligible pairs",fmt(t.n)],["Largest site share",pct(t.largest_weight)]]);
    chart(Object.entries(designs).map(([k,s])=>[s,db.totals.find(r=>r.design===k).largest_weight,k===mode]));
    text("caption","Bars show the largest single station’s share of eligible cases. Replacing five feeds uses direct ECCC observations instead of the previous Canadian series. No Canadian site is counted twice.");
    if(mode==="substitution"){
      const base=db.totals.find(t=>t.design==="expanded"),archive=db.totals.find(t=>t.design==="archive");
      const paired=db.threshold_summary.find(t=>t.mode==="native"&&t.paired===1);
      const prior=db.stations.filter(t=>t.design==="original"&&db.crosscheck.some(r=>r.site.startsWith("C")&&"O"+r.counterpart===t.site)).reduce((v,r)=>v+r.changed,0);
      const fixed=(base.changed-prior+paired.changed_mean)/base.n;
      text("caption","Replacing five Canadian feeds moves the share of changed means from "+pct(base.pooled_share)+" to "+pct(fixed)+" on the same "+fmt(base.n)+" pairs. Adding "+fmt(t.n-base.n)+" more complete pairs raises it to "+pct(t.pooled_share)+". Canada supplies "+pct(archive.n/t.n)+" of this sample. Bars show the largest single station’s share.");
    }
    aside("Mean changed","Three weighting choices",[["One vote per pair",pct(t.pooled_share)],["One vote per station",pct(t.station_share)],["Equal regions, then stations",pct(t.balanced_share)],["Mean |Δ| per pair",deg(t.pooled_mae_c)]],
      "Weights apply only to sites with complete data. The full-sample share could range from "+pct(t.lower_share)+" to "+pct(t.upper_share)+" if incomplete cases are left unresolved.");
  }
  const rows=records.filter(r=>!value("area")||r.region===value("area"));
  text("tableTitle","Coverage by station · "+rows.length+" sites");
  table("Station audit",["Station","Region","Screened","Complete","Changed","Mean |Δ|"],
     rows.map(r=>[r.name,r.region,fmt(r.screened),fmt(r.n),pct(r.share),deg(r.mae_c)]),
     "The region filter applies to this table only. A dash means no complete window pairs. Mean |Δ| is the average absolute difference between daily means.");
}
function setTab(t){
  tab=t;
  for(const b of el("tabs").children)b.setAttribute("aria-pressed",b.dataset.tab===tab);
  el("mode").replaceChildren(...Object.entries(modes[t]).map(([v,s])=>new Option(s,v)));
  if(t==="history")el("mode").value="expanded";
  areas();
}
function areas(){
  const key=tab==="regions"?"shift":value("mode");
  el("area").replaceChildren(new Option("All regions",""),...db.regions.filter(r=>r.design===key).map(r=>new Option(r.region,r.region)));
  paint();
}
for(const b of el("tabs").children)b.onclick=()=>setTab(b.dataset.tab);
el("mode").onchange=areas;el("area").onchange=paint;
el("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark"};
setTab("precision");
