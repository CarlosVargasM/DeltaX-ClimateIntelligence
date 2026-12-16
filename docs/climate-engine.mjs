import {archivedSolar} from './power-solar.mjs';
export const codes={rain:'PRECTOTCORR',tmax:'T2M_MAX',tmin:'T2M_MIN',rh:'RH2M',wind:'WS2M',solar:'ALLSKY_SFC_SW_DWN'};
const F=Number.isFinite;
export function aggregate(values,type){return values.length&&values.every(F)?(type==='sum'?values.reduce((a,b)=>a+b,0):values.reduce((a,b)=>a+b,0)/values.length):null}
export function daysInMonth(ym){const [y,m]=ym.split('-').map(Number);return new Date(Date.UTC(y,m,0)).getUTCDate()}
export function toMonthly(rows){
 const groups=new Map(),seen=new Set();
 for(const r of rows){if(!/^\d{4}-\d{2}-\d{2}$/.test(r.date)||seen.has(r.date)||new Date(r.date+'T00:00:00Z').toISOString().slice(0,10)!==r.date)throw Error('Fecha inválida o duplicada');seen.add(r.date);const month=r.date.slice(0,7);if(!groups.has(month))groups.set(month,[]);groups.get(month).push(r)}
 return [...groups.entries()].sort(([a],[b])=>a.localeCompare(b)).map(([date,g])=>({date,...Object.fromEntries(Object.keys(codes).map(k=>[k,g.length===daysInMonth(date)?aggregate(g.map(r=>r[k]),k==='rain'?'sum':'mean'):null]))}));
}
export function decodeNASA(payload){const p=payload?.properties?.parameter;if(!p?.PRECTOTCORR)throw Error('Respuesta NASA incompleta');
 const rows=Object.keys(p.PRECTOTCORR).filter(d=>/^\d{8}$/.test(d)).sort().map(d=>({date:d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6,8),...Object.fromEntries(Object.entries(codes).map(([k,v])=>{const n=p[v]?.[d],fill=payload.header?.fill_value??-999;return [k,F(n)&&n!==fill&&n>-900?n:null]}))}));return toMonthly(rows)}
export async function queryNASA(site,{start='20150101',end='20251231',fetcher=fetch,archiveBase}={}){
 const original='https://power.larc.nasa.gov/api/temporal/daily/point?';
 const shared={community:'AG',latitude:site.lat,longitude:site.lon,start,end,format:'JSON'};
 const url=original+new URLSearchParams({parameters:Object.values(codes).filter(x=>x!==codes.solar).join(','),...shared});
 const r=await fetcher(url);if(!r.ok)throw Error('NASA HTTP '+r.status);
 const p=await r.json();let solarStatus='no archivada';
 try{
   const q=await archivedSolar(original+new URLSearchParams({parameters:codes.solar,...shared}),fetcher,archiveBase);
   if(q.properties?.parameter?.[codes.solar]){
     p.properties.parameter[codes.solar]=q.properties.parameter[codes.solar];
     p.parameters={...p.parameters,[codes.solar]:q.parameters?.[codes.solar]};
     solarStatus='DeltaX-EarthEngine / NASA POWER';
   }
 }catch(e){solarStatus=e.message}
 const rows=decodeNASA(p);if(!rows.some(r=>Object.keys(codes).some(k=>F(r[k]))))throw Error('Sin observaciones válidas');
 return {rows,url,retrievedAt:new Date().toISOString(),units:Object.fromEntries(Object.entries(codes).map(([k,c])=>[k,p.parameters?.[c]?.units??null])),source:'NASA POWER meteorología',solarStatus};
}
export function quantile(values,p){if(!F(p)||p<0||p>1)throw Error('Cuantil inválido');const a=values.filter(F).sort((x,y)=>x-y);if(!a.length)return null;const index=(a.length-1)*p,lo=Math.floor(index),hi=Math.ceil(index);return a[lo]+(a[hi]-a[lo])*(index-lo)}
export function monthlyReference(rows,k,month,{start=2015,end=2024,min=5}={}){const a=rows.filter(r=>Number(r.date.slice(0,4))>=start&&Number(r.date.slice(0,4))<=end&&Number(r.date.slice(5,7))===month&&F(r[k])).map(r=>r[k]);if(a.length<min)return null;return {n:a.length,mean:aggregate(a,'mean'),p10:quantile(a,.1),p50:quantile(a,.5),p90:quantile(a,.9)}}

// Historical empirical scenarios, not a forecast. Exclude the evaluated year.
export function climateSignal(rows,k,row){if(!row||!F(row[k])||!/^\d{4}-\d{2}$/.test(row.date))return null;const ref=monthlyReference(rows.filter(r=>r.date.slice(0,4)!==row.date.slice(0,4)),k,Number(row.date.slice(5,7)));if(!ref)return null;const delta=row[k]-ref.mean;return {...ref,delta,percent:ref.mean>0&&k==='rain'?100*delta/ref.mean:null,position:row[k]<ref.p10?'below-p10':row[k]>ref.p90?'above-p90':'within-range'}}
