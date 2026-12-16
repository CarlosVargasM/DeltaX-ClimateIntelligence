// Satellite solar products are read only from the central static archive.
const ROOT='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/shared-satellite-archive/data/';
export async function archivedSolar(originalUrl,fetcher=fetch){
 const original=new URL(originalUrl),[temporal,scope]=original.pathname.split('/').slice(-2);
 const parameters=Object.fromEntries(original.searchParams.entries());
 if(parameters.parameters!=='ALLSKY_SFC_SW_DWN')throw Error('Producto solar no reconocido');
 async function get(name){const r=await fetcher(ROOT+name,{redirect:'error'});if(!r.ok)throw Error('Archivo central HTTP '+r.status);return r.json()}
 const manifest=await get('availability.json');
 if(manifest.source!=='DeltaX-EarthEngine')throw Error('Procedencia satelital no autorizada');
 const entry=manifest.nasa_power_solar??{};
 if(entry.status!=='available')throw Error(entry.reason??'Radiación satelital no archivada');
 const query=JSON.stringify([temporal,scope,Object.entries(parameters).sort(([a],[b])=>a<b?-1:a>b?1:0)]);
 const hash=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(query));
 const key=Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('');
 if(!entry.queries?.includes(key))throw Error('Consulta exacta de radiación no archivada');
 const j=await get('nasa-power-solar/'+key+'.json');
 if(j.archive_source!=='DeltaX-EarthEngine'||!j.payload)throw Error('Procedencia satelital no autorizada');
 return j.payload;
}
