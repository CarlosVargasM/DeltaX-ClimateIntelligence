'use strict';
import {queryNASA,monthlyReference,climateSignal} from './climate-engine.mjs';
const CLIMATE=true, S={"SLV":{"name":"El Salvador","site":"San Vicente","lat":13.64,"lon":-88.79,"color":"#96732D"},"PER":{"name":"Perú","site":"Chiclayo","lat":-6.77,"lon":-79.84,"color":"#669DC6"},"DOM":{"name":"Rep. Dominicana","site":"San Juan de la Maguana","lat":18.81,"lon":-71.23,"color":"#E56C63"},"PAN":{"name":"Panamá","site":"Chitré","lat":7.96,"lon":-80.43,"color":"#6F8F5E"}}, M={"rain":["Precipitación","mm","sum"],"tmax":["Temperatura máxima media","°C","mean"],"tmin":["Temperatura mínima media","°C","mean"],"rh":["Humedad relativa","%","mean"],"wind":["Viento a 2 m","m/s","mean"],"solar":["Radiación solar","MJ/m²/día","mean"]}, ids=Object.keys(S), keys=Object.keys(M), $=id=>document.getElementById(id), F=Number.isFinite;
let data={},state={},charts={},map=null,markers={},running=false,mapScope=null;
const format=v=>F(v)?v.toLocaleString('es-CL',{maximumFractionDigits:1}):'—';
function aggregate(values,type){return values.length&&values.every(F)?(type==='sum'?values.reduce((a,b)=>a+b,0):values.reduce((a,b)=>a+b,0)/values.length):null}
function monthDays(ym){let [y,m]=ym.split('-').map(Number);return new Date(Date.UTC(y,m,0)).getUTCDate()}
function toMonthly(rows){const groups={};for(let r of rows)(groups[r.date.slice(0,7)]??=[]).push(r);return Object.entries(groups).sort().map(([date,g])=>({date,...Object.fromEntries(keys.map(k=>[k,g.length===monthDays(date)?aggregate(g.map(r=>r[k]),M[k][2]):null]))}))}
function cache(c,rows){try{localStorage.setItem('dx-'+CLIMATE+'-'+c,JSON.stringify({rows,at:new Date().toISOString()}))}catch{}}
function restore(c){try{const x=JSON.parse(localStorage.getItem('dx-'+CLIMATE+'-'+c));if(Array.isArray(x?.rows)&&x.rows.length){data[c]=x.rows;state[c]='Copia local '+x.at;}}catch{}}
function num(v){return F(v)&&v>-900?v:null}
async function query(c){const r=await queryNASA(S[c]);data[c]=r.rows;state[c]='NASA POWER · '+r.retrievedAt+' · Radiación: '+r.solarStatus;cache(c,r.rows)}
function scope(){return $('country').value==='ALL'?ids:[$('country').value]}
function windowRows(c){let a=data[c]||[],w=$('window').value;return w==='all'?a:CLIMATE?a.slice(-Number(w)):a.slice(0,Number(w))}
function reference(c,k,month){return monthlyReference(data[c]||[],k,month)?.mean??null}
function stats(a){const v=a.filter(F);return v.length?{count:v.length,mean:aggregate(v,'mean'),min:Math.min(...v),max:Math.max(...v),sum:aggregate(v,'sum'),sd:Math.sqrt(aggregate(v.map(x=>(x-aggregate(v,'mean'))**2),'mean'))}:{count:0,mean:null,min:null,max:null,sum:null,sd:null}}
function chartOption(){return {animation:false,backgroundColor:'transparent',textStyle:{fontFamily:'Arial,Helvetica,sans-serif',color:'#585852',fontSize:10},tooltip:{trigger:'axis',axisPointer:{type:'cross'},backgroundColor:'#F8F6EF',borderColor:'#B8C8B9',textStyle:{color:'#121210'}},legend:{top:1,type:'scroll',textStyle:{color:'#585852',fontSize:10}},grid:{left:44,right:18,top:27,bottom:40},xAxis:{type:'category',axisLabel:{color:'#585852',hideOverlap:true},axisLine:{lineStyle:{color:'#A4B59D'}}},yAxis:{type:'value',scale:true,axisLabel:{color:'#585852'},splitLine:{lineStyle:{color:'#D5DFD2'}}},dataZoom:[{type:'inside'},{type:'slider',height:10,bottom:6,textStyle:{color:'#585852'}}]}}
function hexIcon(color,value){return L.divIcon({className:'climate-hex',iconSize:[66,38],iconAnchor:[33,19],html:'<svg viewBox="0 0 66 38" width="66" height="38"><path d="M11 1H55L65 19 55 37H11L1 19Z" fill="'+color+'" stroke="#c1d1df" stroke-width="1"/><text x="33" y="22" text-anchor="middle" fill="#07121c" font-size="10" font-family="Consolas" font-weight="bold">'+value+'</text></svg>'})}

// Frames the selected scope; a later resize repeats it unless the user has moved the map.
let mapMoved=false;
function frameMap(){const c=$('country').value;mapMoved=false;if(c==='ALL')map.fitBounds(ids.map(c=>[S[c].lat,S[c].lon]),{padding:[25,25],animate:false});else map.setView([S[c].lat,S[c].lon],7,{animate:false})}
function init(){if(window.echarts){for(let id of ['mainchart','comparechart','heatchart'])charts[id]=echarts.init($(id),null,{renderer:'canvas'});new ResizeObserver(()=>Object.values(charts).forEach(c=>c.resize())).observe(document.querySelector('.grid'))}else for(let id of ['mainchart','comparechart','heatchart'])$(id).textContent='Biblioteca gráfica no disponible; revisa los datos de la tabla.';
 if(window.L){map=L.map('map').fitBounds(ids.map(c=>[S[c].lat,S[c].lon]),{padding:[16,16]});for(let c of ids){let s=S[c];markers[c]=L.marker([s.lat,s.lon],{icon:hexIcon(s.color,'—')}).addTo(map).bindTooltip(s.site).on('click',()=>{$('country').value=c;render()})}for(const e of ['mousedown','wheel','touchstart','keydown'])$('map').addEventListener(e,()=>{mapMoved=true},{passive:true,capture:true});new ResizeObserver(()=>{map.invalidateSize({animate:false});if(!mapMoved)frameMap()}).observe($('map'))}else $('map').textContent=ids.map(c=>S[c].site+': '+S[c].lat+', '+S[c].lon).join(' | ')}

function attention(c,k,r){
 let v=r[k];if(!F(v))return null;
 if(CLIMATE){const assessment=climateSignal(data[c]||[],k,r);if(!assessment)return null;let ref=assessment.mean,diff=assessment.delta;
 if(k==='rain'&&ref>=10&&(v<=ref*.5||v>=ref*1.5))return {level:'watch',msg:'Precipitación '+(v<ref?'inferior':'superior')+' en '+format(Math.abs(100*diff/ref))+' % a referencia mensual independiente · n='+assessment.n};
 if((k==='tmax'||k==='tmin')&&Math.abs(diff)>=2)return {level:'watch',msg:'Anomalía térmica '+format(diff)+' °C · referencia independiente n='+assessment.n};
 return null;}
 if(k==='rain'&&v>=20)return {level:'warning',msg:'Lluvia diaria ≥20 mm'};
 if(k==='tmax'&&v>=35)return {level:'warning',msg:'Máxima ≥35 °C'};
 if(k==='wind'&&v>=50)return {level:'warning',msg:'Ráfaga ≥50 km/h'};
 if(k==='balance'&&v<=-5)return {level:'watch',msg:'Déficit lluvia−ET₀ ≥5 mm (no balance del suelo)'};
 return null;
}
function attentionPanel(cs,k,mode){
 const entries=[];for(const c of cs)for(const r of windowRows(c)){let s=attention(c,k,r);if(s)entries.push({c,r,...s})}
 entries.sort((a,b)=>Number(b.level==='warning')-Number(a.level==='warning')||b.r.date.localeCompare(a.r.date));
 $('dxAlert').textContent=entries.length?S[entries[0].c].site+' · '+entries[0].r.date+' · '+entries[0].msg:(cs.some(c=>windowRows(c).some(r=>climateSignal(data[c]||[],k,r)!==null))?(['rain','tmax','tmin'].includes(k)?'Sin señales destacadas según criterio exploratorio.':'Variable sin criterio de alerta configurado.'):'Sin observaciones y referencia comparables para evaluar señales.');
 const box=$('signals');if(entries.length){const block=document.createElement('div');for(const a of entries.slice(0,8)){const d=document.createElement('div');d.className='dx-signal dx-'+a.level;d.textContent=S[a.c].site+' · '+a.r.date+' · '+a.msg;block.append(d)}box.prepend(block)}
 if(['line','bar','area'].includes(mode)&&charts.mainchart){const option=charts.mainchart.getOption();charts.mainchart.setOption({series:option.series.map(s=>{let c=cs.find(c=>S[c].name===s.name);return c?{markPoint:{symbol:'diamond',symbolSize:13,label:{show:false},itemStyle:{color:'#ff826e'},data:entries.filter(a=>a.c===c).map(a=>({name:a.msg,coord:[a.r.date,a.r[k]],value:a.r[k]}))}}:{}})});}
 window.dxSync?.();
}

function render(){let k=$('metric').value,mode=$('mode').value,cs=scope(),unit=M[k][1],dates=[...new Set(cs.flatMap(c=>windowRows(c).map(r=>r.date)))].sort(),series=[];
 $('unit').textContent=M[k][0]+' · '+unit;
 $('tiles').innerHTML=ids.map(c=>{let a=windowRows(c),v=aggregate(a.map(r=>r[k]),M[k][2]);return '<button class="tile '+($('country').value===c?'active':'')+'" style="--c:'+S[c].color+'" data-c="'+c+'">'+S[c].name+' · '+S[c].site+'<strong>'+format(v)+' '+unit+'</strong><small>'+ (a.length?(M[k][2]==='sum'?'Acumulado':'Promedio')+' · '+a.length+' '+(CLIMATE?'meses':'días'):'Sin datos')+'</small></button>'}).join('');
 $('tiles').querySelectorAll('button').forEach(b=>b.onclick=()=>{$('country').value=b.dataset.c;render()});
 let x=dates, displayUnit=unit;
 if(mode==='reference'){x=dates;displayUnit=unit;}
 if(mode==='season'){x=Array.from({length:12},(_,i)=>String(i+1).padStart(2,'0'));displayUnit=unit}
 if(mode==='indexed')displayUnit='Índice base 100';
 for(let c of cs){let rows=windowRows(c),lookup=Object.fromEntries(rows.map(r=>[r.date,r])),first=rows.find(r=>F(r[k])&&r[k]!==0)?.[k],acc=0,validAccum=true;
 let values=x.map(d=>{let r=lookup[d],v=r?.[k]??null;if(mode==='season'){let a=rows.filter(t=>t.date.slice(5,7)===d).map(t=>t[k]).filter(F);return aggregate(a,'mean')}if(mode==='anomaly'){let ref=reference(c,k,Number(d.slice(5,7)));return F(v)&&F(ref)?v-ref:null}if(mode==='indexed')return F(v)&&F(first)?100*v/first:null;if(mode==='accum'){if(!F(v))validAccum=false;return validAccum?(acc+=v):null}return F(v)?v:null});
 if(mode==='reference'){const ranges=x.map(d=>monthlyReference(data[c]||[],k,Number(d.slice(5,7))));series.push({name:S[c].site+' P10',type:'line',data:ranges.map(r=>r?.p10??null),lineStyle:{opacity:0},stack:'range-'+c,symbol:'none',tooltip:{show:false}},{name:S[c].site+' P10–P90',type:'line',data:ranges.map(r=>r?r.p90-r.p10:null),stack:'range-'+c,symbol:'none',lineStyle:{opacity:0},areaStyle:{color:S[c].color,opacity:.16},tooltip:{show:false}},{name:S[c].site+' mediana',type:'line',data:ranges.map(r=>r?.p50??null),symbol:'none',lineStyle:{type:'dashed',color:S[c].color,opacity:.8}},{name:S[c].name,type:'line',data:values,itemStyle:{color:S[c].color},showSymbol:false,connectNulls:false});continue}
 if(mode==='range'){for(let z of ['tmax','tmin'])series.push({name:S[c].name+' '+(z==='tmax'?'máx':'mín'),type:'line',data:x.map(d=>lookup[d]?.[z]??null),itemStyle:{color:S[c].color},lineStyle:{type:z==='tmin'?'dashed':'solid'},showSymbol:false});displayUnit='°C';continue}
 series.push({name:S[c].name,type:mode==='bar'?'bar':'line',data:values,showSymbol:x.length<20,connectNulls:false,itemStyle:{color:S[c].color},lineStyle:{width:2},...(mode==='area'?{areaStyle:{opacity:.12}}:{})});
 }
 if(charts.mainchart){let o=chartOption();o.xAxis.data=x;o.yAxis.name=displayUnit;o.series=series;charts.mainchart.setOption(o,true)}
 $('historynote').textContent=mode==='reference'?'Banda empírica P10–P90 y mediana del mismo mes 2015–2024; mínimo 5 observaciones. No es intervalo predictivo.':mode==='anomaly'?'Anomalía respecto al mismo mes 2015–2024 (mínimo 5 observaciones).':mode==='indexed'?'Índice respecto a la primera observación no nula y distinta de cero de cada serie; no es variación porcentual de temperatura.':mode==='accum'?'Acumulado válido solo para magnitudes aditivas; no usar con temperatura o probabilidades.':mode==='range'?'Temperatura máxima y mínima por localidad; línea discontinua = mínima.':'Zoom y cursor · valores ausentes sin interpolar · datos de referencia puntual.';
 if(charts.comparechart){let o=chartOption();o.legend={show:false};o.dataZoom=[];o.grid={left:82,right:25,top:10,bottom:25};o.xAxis={type:'value',axisLabel:{color:'#585852'},splitLine:{lineStyle:{color:'#D5DFD2'}}};o.yAxis={type:'category',data:cs.map(c=>S[c].name),axisLabel:{color:'#585852',fontSize:9}};o.tooltip={trigger:'item'};o.series=[{type:'bar',data:cs.map(c=>({value:aggregate(windowRows(c).map(r=>r[k]),M[k][2]),itemStyle:{color:S[c].color}})),label:{show:true,position:'right',color:'#585852',formatter:p=>format(p.value)}}];charts.comparechart.setOption(o,true)}
 if(charts.heatchart){let hx=CLIMATE?Array.from({length:12},(_,i)=>String(i+1).padStart(2,'0')):dates,vals=[];cs.forEach((c,yi)=>hx.forEach((d,xi)=>{let a=windowRows(c).filter(r=>CLIMATE?r.date.slice(5,7)===d:r.date===d).map(r=>r[k]).filter(F),v=aggregate(a,'mean');if(F(v))vals.push([xi,yi,v])}));let nums=vals.map(a=>a[2]),lo=nums.length?Math.min(...nums):0,hi=nums.length?Math.max(...nums):1;charts.heatchart.setOption({animation:false,textStyle:{color:'#585852',fontSize:9},tooltip:{formatter:p=>S[cs[p.data[1]]].name+' · '+hx[p.data[0]]+': '+format(p.data[2])+' '+unit},grid:{left:80,right:12,top:10,bottom:39},xAxis:{type:'category',data:hx,axisLabel:{color:'#585852',fontSize:9,hideOverlap:true}},yAxis:{type:'category',data:cs.map(c=>S[c].name),axisLabel:{color:'#585852',fontSize:9}},visualMap:{min:lo,max:hi===lo?lo+1:hi,calculable:false,orient:'horizontal',left:'center',bottom:0,itemWidth:8,itemHeight:60,textStyle:{color:'#585852',fontSize:9},inRange:{color:['#204263','#3eabb1','#f3cc61','#ec714b']}},series:[{type:'heatmap',data:vals,label:{show:hx.length<=14,fontSize:9,color:'#101820',formatter:p=>format(p.data[2])}}]},true)}
 $('signals').innerHTML=cs.map(c=>{let rows=windowRows(c),a=stats(rows.map(r=>r[k]));let more=CLIMATE?'Desv. estándar: '+format(a.sd)+' · Meses válidos: '+a.count+'/'+rows.length:('Días calor ≥35 °C: '+rows.filter(r=>F(r.tmax)&&r.tmax>=35).length+' · Lluvia ≥20 mm: '+rows.filter(r=>F(r.rain)&&r.rain>=20).length+' · Ráfaga ≥50 km/h: '+rows.filter(r=>F(r.wind)&&r.wind>=50).length);return '<div class="sig"><b>'+S[c].name+' · '+S[c].site+'</b><strong>'+format(M[k][2]==='sum'?(a.count===rows.length?a.sum:null):a.mean)+' '+unit+'</strong><small>Min '+format(a.min)+' · Máx '+format(a.max)+' · '+more+'</small><small>'+ (a.count?'Cobertura '+a.count+'/'+rows.length:'Sin datos disponibles')+'</small></div>'}).join('');
 if(map){for(const c of ids){let a=windowRows(c),v=aggregate(a.map(r=>r[k]),M[k][2]);markers[c].setIcon(hexIcon(F(v)?S[c].color:'#8796a3',format(v)));markers[c].setTooltipContent(S[c].site+' · '+format(v)+' '+unit+' · referencia puntual');markers[c].setOpacity(cs.includes(c)?1:0);}
 const country=$('country').value;if(mapScope!==country){mapScope=country;frameMap()}}
 attentionPanel(cs,k,mode);
 $('source').textContent=ids.map(c=>S[c].name+': '+(state[c]||'Sin datos')).join(' | ');
}
async function refresh(){if(running)return;running=true;$('refresh').disabled=true;$('status').textContent='';let n=0;await Promise.all(ids.map(async c=>{try{await query(c);n++}catch(e){state[c]=(state[c]||'Sin datos')+' · '+e.message;console.warn('NASA '+c,e.message)}try{render()}catch(e){console.error('Render '+c,e)}}));$('status').textContent=n===4?'':'Datos no actualizados; revisar fuentes.';$('refresh').disabled=false;running=false}
for(let k of keys){let o=document.createElement('option');o.value=k;o.textContent=M[k][0];$('metric').append(o)}
for(let c of ids)restore(c);
function syncMode(){let k=$('metric').value;{let option=$('mode').querySelector('[value="accum"]');option.disabled=M[k][2]!=='sum';if(option.disabled&&$('mode').value==='accum')$('mode').value='line'}let idx=$('mode').querySelector('[value="indexed"]');idx.disabled=M[k][1]==='°C';if(idx.disabled&&$('mode').value==='indexed')$('mode').value='line'}
for(let id of ['metric','country','window','mode'])$(id).onchange=()=>{syncMode();render()};$('refresh').onclick=refresh;
$('export').onclick=()=>{let rows=[['pais','localidad','lat','lon','fecha',...keys,'fuente']];for(let c of scope())for(let r of windowRows(c))rows.push([S[c].name,S[c].site,S[c].lat,S[c].lon,r.date,...keys.map(k=>r[k]??''),state[c]||'']);let csv=rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n'),u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=u;a.download='DeltaX-'+(CLIMATE?'Climate':'Forecast')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
try{init()}catch(e){console.warn('Inicialización visual',e.message)}syncMode();try{render()}catch(e){console.error('Render inicial',e)}refresh();
// Isolated point query: do not overwrite or relabel any national series/cache.
let dxLocalRevision=0;
globalThis.addEventListener("deltax:cooperative",async({detail:c})=>{
  const rev=++dxLocalRevision, out=document.getElementById("dx-local-climate");
  if(!out)return;
  out.replaceChildren();if(!c)return;if(c.lat===null||c.lon===null){out.textContent="Sin coordenada de referencia.";return;}
  out.textContent="Consultando NASA POWER: "+c.label;
  try{
    const result=await queryNASA({lat:c.lat,lon:c.lon});
    if(rev!==dxLocalRevision)return;
    const header=document.createElement("p");header.textContent=c.label+" · NASA POWER (grilla puntual, no estación ni promedio territorial) · "+result.rows.length+" registros · "+result.retrievedAt;
    const a=document.createElement("a");a.href=result.url;a.textContent="Fuente y consulta";a.target="_blank";a.rel="noopener";
    const table=document.createElement("table");const tr=table.insertRow();["Fecha",...Object.keys(result.units)].forEach(k=>{const th=document.createElement("th");th.textContent=k;tr.append(th)});
    for(const row of result.rows.slice(-12)){const tr=table.insertRow();[row.date,...Object.keys(result.units).map(k=>row[k])].forEach(v=>tr.insertCell().textContent=v??"—")}
    const button=document.createElement("button");button.type="button";button.textContent="Exportar consulta puntual";
    button.onclick=()=>{const keys=Object.keys(result.units),csv=[["cooperative_id","lat","lon","date",...keys].join(","),...result.rows.map(r=>[c.id,c.lat,c.lon,r.date,...keys.map(k=>r[k]??"")].join(","))].join("\n"),u=URL.createObjectURL(new Blob([csv],{type:"text/csv"})),link=document.createElement("a");link.href=u;link.download=c.id+"-climate-reference.csv";link.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
    out.replaceChildren(header,a,table,button);
  }catch(err){if(rev===dxLocalRevision)out.textContent="Consulta sin datos: "+err.message;}
});
