import {loadCava,CAVA_EVIDENCE} from "./cava-result.mjs";
export function mountCava(doc=document,win=window,fetcher=fetch){
 const root=doc.getElementById("dx-cava-context");if(!root)return;
 let generation=0;
 function clear(){generation++;root.hidden=true;root.replaceChildren();}
 doc.addEventListener("change",e=>{if(e.target?.id==="dx-master-select")clear();});
 doc.addEventListener("click",e=>{if(e.target?.id==="dx-master-refresh")clear();});
 win.addEventListener("deltax:cooperative",async e=>{
  clear();if(e.detail?.id!=="SV-05")return;
  const g=generation;root.hidden=false;root.textContent="Consultando resultado CAVA verificado…";
  try{
   const rows=await loadCava(fetcher);if(g!==generation)return;
   const make=(tag,text)=>{const el=doc.createElement(tag);el.textContent=text;return el;};
   const title=make("h2","CAVA PYTHON / CLIMA HISTÓRICO · SAN CARLOS DOS");
   const t=make("table","");const header=t.createTHead().insertRow();
   for(const h of ["Celda","Período","Días","Temperatura media (°C)","Lluvia media (mm/día)"]){const th=make("th",h);header.append(th);}
   const body=t.createTBody();const fmt=x=>x.toLocaleString("es",{maximumFractionDigits:2});
   for(const a of rows){const row=body.insertRow();for(const v of [a.cell,a.year==="2026"?"2026 ene–abr":a.year,a.days,fmt(a.temp),fmt(a.rain)])row.insertCell().textContent=String(v);}
   const note=make("small","Dos celdas regionales; 2026 incompleto. No mediciones de toda la cooperativa ni proyección futura.");
   const link=make("a","Evidencia FAO CAVA / MRV");link.href=CAVA_EVIDENCE;
   root.replaceChildren(title,t,note,doc.createTextNode(" · "),link);
  }catch{if(g===generation)root.textContent="Resultado CAVA no disponible; no se estiman valores.";}
 });
}
if(typeof document!=="undefined")mountCava();
