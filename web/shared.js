(()=>{
const menu=document.querySelector("#switcher"),root=document.documentElement,t=document.querySelector("#theme");
function sync(){t.textContent=root.dataset.theme==="dark"?"☀":"◐";t.setAttribute("aria-label",root.dataset.theme==="dark"?"Use light theme":"Use dark theme")}
let saved=null;try{saved=localStorage.getItem("cda-mode")}catch{}
root.dataset.theme=saved==="dark"||saved==="light"?saved:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";
sync();
t.onclick=()=>{root.dataset.theme=root.dataset.theme==="dark"?"light":"dark";sync();try{localStorage.setItem("cda-mode",root.dataset.theme)}catch{}};
document.addEventListener("click",e=>{if(!menu.contains(e.target))menu.open=false});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&menu.open){menu.open=false;menu.querySelector("summary").focus()}});
const q=new URLSearchParams(location.search),z=q.get("zone"),d=q.get("date");
if(location.pathname.endsWith("Explore.html")&&z&&d&&typeof inspect==="function"&&Object.hasOwn(atlas,z)&&/^\d{4}-\d\d-\d\d$/.test(d)&&d>=start&&d<=end&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d)inspect(z,d);
})();
