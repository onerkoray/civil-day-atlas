(()=>{
const cases=__PROFILES__,el=id=>document.getElementById(id);
const pos=(i,r)=>[119+Math.sin(i*Math.PI/48)*r,119-Math.cos(i*Math.PI/48)*r];
function show(i){
 const [zone,day,secs,slots,description]=cases[i],h=secs/3600;
 el('place').textContent=zone.replaceAll('_',' ');
 el('when').textContent=day;
 el('span').textContent=Math.floor(h)+' h'+(h%1?' '+Math.round(h%1*60)+' min':'');
 el('reason').textContent=description;
 el('detailLink').href='Explore.html?zone='+encodeURIComponent(zone)+'&date='+day;
 let s='<circle cx="119" cy="119" r="66" fill="none" stroke="#3a3f49" stroke-dasharray="2 5"/>';
 for(let i=0;i<96;i++){
  const [x,y]=pos(i+.5,slots[i]===2?63:69),[u,v]=pos(i+.5,86);
  const c=slots[i]===0?'#c88626':slots[i]===2?'#3fa27a':i%4===0?'#b9c4f5':'#7d93f0';
  s+='<path d="M'+x+' '+y+'L'+u+' '+v+'" stroke="'+c+'" stroke-width="3.6" stroke-linecap="round"/>';
  if(i%12===0){const [tx,ty]=pos(i,103);s+='<text x="'+tx+'" y="'+(ty+4)+'" font-size="11" fill="#8b919a" text-anchor="middle">'+String(i/4).padStart(2,'0')+'</text>'}
 }
 const gap=slots.indexOf(0),rep=slots.indexOf(2),a=(gap>=0?gap:rep)+.5;
 const [x,y]=pos(a,60);
 s+='<path d="M119 119L'+x+' '+y+'" stroke="'+(gap>=0?'#c88626':'#3fa27a')+'" stroke-width="2.3"/><circle cx="119" cy="119" r="5" fill="#fff"/><text x="119" y="148" text-anchor="middle" font-size="10" letter-spacing="1" fill="#8b919a">LOCAL TIME</text>';
 el('ring').innerHTML=s;el('ring').setAttribute('aria-label',description);
}
cases.forEach((c,i)=>el('case').add(new Option(c[0].split('/').pop().replaceAll('_',' ')+' · '+c[1].slice(0,4),i)));
el('case').onchange=()=>show(+el('case').value);show(0);
const buttons=[...el('groups').children],cards=[...el('catalogue').children];
let group=0;
function filter(){
 const term=el('find').value.trim().toLowerCase();
 buttons.forEach((b,i)=>b.setAttribute('aria-pressed',i===group));
 cards.forEach(c=>c.hidden=!!((group&&c.dataset.group!=group)||!(c.textContent+' '+c.dataset.tags).toLowerCase().includes(term)));
 el('none').hidden=cards.some(c=>!c.hidden);
}
buttons.forEach((b,i)=>b.onclick=()=>{group=i;filter()});
el('find').oninput=filter;el('clear').onclick=()=>{group=0;el('find').value='';filter()};
})();
