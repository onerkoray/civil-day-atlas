'use strict';
const $=id=>document.getElementById(id);
const DAY=86400, start='1970-01-01',end='2025-12-31';
const fmt=x=>x.toLocaleString('en-US');
const stamp=t=>new Date(t*1000).toISOString().slice(0,19).replace('T',' ');
const clock=v=>v===DAY?'24:00:00':stamp(v).slice(-8);
function dur(t){
 if(t===0)return '0 h';
 const h=Math.floor(t/3600),m=Math.floor(t/60)%60,s=t%60;
 return [h&&h+' h',m&&m+' m',s&&s+' s'].filter(Boolean).join(' ');
}
const options=(id,items)=>$(id).replaceChildren(...items.map(([v,t])=>new Option(t,v)));
const keys=Object.keys(atlas);
options('zone',keys.map(z=>[z,z.replaceAll('_',' ')]));
options('area',[['','All regions'],...[...new Set(keys.map(z=>z.split('/')[0]))].map(k=>[k,k])]);
options('year',[['','All years'],...Array.from({length:56},(_,i)=>[2025-i,2025-i])]);
const presets=[['Half-hour jump','Australia/Lord_Howe','2025-10-05'],['24 ticks','Asia/Kathmandu','1986-01-01'],['Split date','America/St_Johns','1988-10-30'],['Skipped date','Pacific/Apia','2011-12-30'],['Seconds','Africa/Monrovia','1972-01-07'],['Rollback','Africa/Casablanca','2025-02-23']];
const events=keys.flatMap(z=>atlas[z][2].map(r=>[z,...r.slice(0,7)])).sort((a,b)=>b[1].localeCompare(a[1])||a[0].localeCompare(b[0],'en'));
const names=['zone','date','seconds','missing_s','repeated_s','components','hourly_ticks','quarter_ticks'];
function csv(rows,name,extra=[]){
 const q=s=>'"'+String(s).replaceAll('"','""')+'"';
 const content=[['tzdb',...names,...extra],...rows.map(r=>[summary.tzdb,...r])].map(r=>r.map(q).join(',')).join('\r\n');
 const a=document.createElement('a');a.download=name+'.csv';a.href=URL.createObjectURL(new Blob([content],{type:'text/csv;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}
function lookup(z,d){
 const [runs,omitted,special]=atlas[z];
 const hit=([a,b])=>a<=d&&d<b;
 if(omitted.some(hit))return null;
 const e=special.find(r=>r[0]===d);
 if(e)return e;
 const r=runs.find(hit);
 if(!r)throw Error('Unclassified date');
 const t=Date.parse(d+'T00:00:00Z')/1000-r[2];
 return [d,DAY,0,0,1,24,96,[[t,t+DAY,r[2]]]];
}
function strip(parts,d){
 const base=Date.parse(d+'T00:00:00Z')/1000;
 const ranges=parts.map(([a,b,o])=>[a+o-base,b+o-base]);
 const cuts=[...new Set([0,DAY,...ranges.flat()])].sort((a,b)=>a-b);
 const marks=[];
 for(let i=1;i<cuts.length;i++){
  const u=cuts[i-1],v=cuts[i],n=ranges.filter(([l,r])=>l<=u&&v<=r).length;
  if(n!==1)marks.push([u,v,n]);
 }
 let cells='';
 for(let i=0;i<24;i++){
  let inner='';
  for(const [a,b,n] of marks){
   const x=Math.max(i*3600,a),y=Math.min((i+1)*3600,b);
   if(x<y)inner+=`<span class="anomaly ${n?'repeat':''}" style="left:${(x%3600)/36}%;width:${(y-x)/36}%"></span>`;
  }
  cells+=`<div class="cell" title="${clock(i*3600)}">${inner}</div>`;
 }
 const msg=marks.length?marks.map(([a,b,n])=>`<b>${n?'Repeated':'Missing'}</b> · ${clock(a)} – ${clock(b)} (${dur(b-a)})`).join('<br>'):'Every clock label occurs once.';
 return `<div class="scale" aria-hidden="true">${cells}</div><div class="ticks">${['00','04','08','12','16','20','24'].map(h=>'<span>'+h+':00</span>').join('')}</div><p class="clockNote">${msg}</p>`;
}
let current;
function inspect(z,d){
 $('zone').value=z;$('date').value=d;
 $('prev').disabled=d===start;$('next').disabled=d===end;
 document.querySelectorAll('#examples button').forEach((b,i)=>b.setAttribute('aria-pressed',presets[i][1]===z&&presets[i][2]===d));
 const r=lookup(z,d);
 $('save').disabled=!r;current=null;
 if(!r){$('day').innerHTML='<div class="view"><h2>Excluded from analysis</h2><p>This date falls in or next to an interval of unspecified local time. No duration is assigned.</p></div>';return}
 const [,s,missing,repeated,components,hourly,q,parts]=r;
 current=[z,...r.slice(0,7)];
 const rate=100*(s-DAY)/DAY;
 const at=(step,v)=>parts.reduce((n,[a,b])=>n+Math.floor((b-1-v)/step)-Math.floor((a-1-v)/step),0);
 const cuts=[...new Set([0,3600,...parts.flatMap(([a,b])=>[a,b].map(t=>(t%3600+3600)%3600))])].sort((a,b)=>a-b);
 const normal=cuts.slice(1).reduce((n,x,i)=>n+(at(3600,cuts[i])===24?x-cuts[i]:0),0);
 const status=!s?'Skipped date':components>1?'Split date':s===DAY?'Ordinary date':s<DAY?'Short day':'Long day';
 const explanation=!s?'There was no local date to use as a denominator. A missing count here is not a measured zero.':s===DAY?'A 24-hour denominator matches this date.':`For a constant flow, dividing the total by 24 hours gives a rate ${Math.abs(rate).toFixed(3)}% ${rate<0?'below':'above'} the rate using actual duration.`;
 const intervals=parts.map(([a,b,o])=>`<code>${stamp(a)} → ${stamp(b)} &nbsp; (${o>=0?'+':'−'}${clock(Math.abs(o))})</code>`).join('');
 const note=components>1?'This date stops and resumes after another local date intervenes.':parts.length>1?'The pieces touch in UTC. The local offset changes between them.':'';
 $('day').innerHTML=`<div class="view"><div class="pair"><div class="tag">Elapsed time</div><div class="badge">${status}</div></div><div class="amount" id="duration">${dur(s)}</div><div class="pair"><span>${z.replaceAll('_',' ')} · ${d}</span></div>
 ${strip(parts,d)}<div class="intervals"><strong>UTC pieces · local offset in parentheses</strong>${intervals||'<p>No instants carry this date.</p>'}${note}</div>
 <div class="sim"><label for="origin">Shift the UTC sampling grid <output id="phase">+00:00</output></label>
 <input id="origin" type="range" min="0" max="3599" value="0" step="1">
 <p>${fmt(normal)} of 3,600 start offsets give exactly 24 hourly readings. Shift resets on date change.</p></div></div>
 <aside><div class="tag">Sampling audit</div><h3>What would a sensor record?</h3>
 <div class="pair"><span>Hourly readings</span><strong id="countH">${hourly}</strong></div>
 <div class="pair"><span>15-minute readings</span><strong id="countQ">${q}</strong></div>
 <div class="pair"><span>Hourly count × 1 h</span><strong id="proxy">${dur(hourly*3600)}</strong></div>
 <div class="pair"><span>Fixed denominator error</span><strong>${s?(rate>0?'+':'')+rate.toFixed(3)+'%':'Undefined'}</strong></div>
 <p>${explanation}</p><p id="effect"></p></aside>`;
 function shift(){
  const v=Number($('origin').value),h=at(3600,v),q=at(900,v);
  $('phase').textContent='+'+clock(v).slice(3)+' min:sec';
  $('countH').textContent=h;$('countQ').textContent=q;$('proxy').textContent=dur(h*3600);
  $('effect').textContent=h*3600===s?'The hourly count matches elapsed hours at this offset.':'At this offset, the hourly count '+(h*3600>s?'overstates':'understates')+' exposure by '+dur(Math.abs(h*3600-s))+'.';
  current=[z,...r.slice(0,7),v,h,q];
 }
 $('origin').oninput=shift;shift();
}
for(const [label,z,d] of presets){
 const b=document.createElement('button');b.textContent=label;b.onclick=()=>inspect(z,d);$('examples').append(b);
}
function change(){
 if($('date').checkValidity())inspect($('zone').value,$('date').value);
 else{$('day').innerHTML='<div class="view">Select a valid date from 1970 through 2025.</div>';$('save').disabled=$('prev').disabled=$('next').disabled=true;current=null}
}
$('zone').onchange=change;$('date').onchange=change;
for(const [id,n] of [['prev',-1],['next',1]])$(id).onclick=()=>{$('date').valueAsNumber+=n*86400000;change()};
$('save').onclick=()=>{if(current)csv([current],'civil-day-'+current[1],['shift_s','shifted_hourly_ticks','shifted_quarter_ticks'])};
$('theme').onclick=()=>{const e=document.documentElement;e.dataset.theme=e.dataset.theme==='light'?'dark':'light'};
$('stats').innerHTML=[[summary.anomalous,'Exceptional dates'],[summary.hourly_mismatch,'Hourly mismatches'],[summary.split,'Split dates'],[summary.skipped,'Skipped dates']].map(([a,b])=>`<div><strong>${fmt(a)}</strong><span>${b}</span></div>`).join('');
let found=[],page=0;
function search(){
 const k=$('kind').value;
 found=events.filter(([z,d,s,, ,c,h,q])=>
 (!$('area').value||z.startsWith($('area').value+'/'))&&d.startsWith($('year').value)&&
 ({all:true,short:s>0&&s<DAY,long:s>DAY,skip:!s,split:c>1,hidden:h===24&&s!==DAY,hour:h*3600!==s,quarter:q*900!==s})[k]);
 page=0;draw();
}
function draw(){
 const lo=page*10,hi=Math.min(found.length,lo+10);
 $('rows').innerHTML=found.slice(lo,hi).map(([z,d,s,,,c,h,q],i)=>`<tr><td><button class="link" data-i="${i}">${z}</button></td><td>${d}</td><td>${dur(s)}</td><td>${c}</td><td>${h}</td><td>${q}</td></tr>`).join('')||'<tr><td colspan="6">No matching dates. Try a different year or region.</td></tr>';
 for(const b of $('rows').querySelectorAll('button'))b.onclick=()=>{const [z,d]=found[lo+Number(b.dataset.i)];inspect(z,d);$('inspect').scrollIntoView();$('zone').focus({preventScroll:true})};
 $('range').textContent=found.length?`${fmt(lo+1)}–${fmt(hi)} of ${fmt(found.length)} matching dates`:'0 matches';
 $('back').disabled=!page;$('forward').disabled=hi===found.length;$('export').disabled=!found.length;
}
for(const id of ['area','kind','year'])$(id).onchange=search;
$('back').onclick=()=>{page--;draw()};$('forward').onclick=()=>{page++;draw()};
$('export').onclick=()=>csv(found,'civil-day-atlas-selection');
inspect(presets[0][1],presets[0][2]);search();
