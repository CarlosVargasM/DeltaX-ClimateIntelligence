// NASA POWER meteorology is reanalysis; solar is satellite-derived.
export async function archivedSolar(originalUrl,fetcher=fetch,base=globalThis.DELTAX_EARTHENGINE_API){
 if(!base)throw Error('Archivo central de radiación no configurado');
 const original=new URL(originalUrl);
 const [temporal,scope]=original.pathname.split('/').slice(-2);
 const parameters=Object.fromEntries(original.searchParams.entries());
 if(parameters.parameters!=='ALLSKY_SFC_SW_DWN')throw Error('Producto solar no reconocido');
 const endpoint=new URL('api/satellite/nasa-power-solar',base.replace(/\/?$/,'/'));
 const r=await fetcher(endpoint.href,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({temporal,scope,parameters}),redirect:'error'});
 if(!r.ok)throw Error('Radiación satelital no archivada · HTTP '+r.status);
 const j=await r.json();
 if(j.archive_source!=='DeltaX-EarthEngine'||!j.payload)throw Error('Procedencia satelital no autorizada');
 return j.payload;
}
