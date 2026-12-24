// Shared spatial adapter for DeltaX Risk, Water and Biodiversity.
export const countries={SLV:'El Salvador',PER:'Perú',DOM:'República Dominicana',PAN:'Panamá'};
export function polygon(raw,t){
 let f;
 if(raw?.type==='FeatureCollection'){
  const valid=raw.features.filter(x=>['Polygon','MultiPolygon'].includes(x?.geometry?.type)&&t.booleanValid(x)&&t.area(x)>0);
  if(!valid.length)throw Error('No hay polígonos válidos');
  f=valid.length===1?valid[0]:t.union(t.featureCollection(valid));
  if(valid.length!==raw.features.length)f={...f,properties:{...f.properties,excludedGeometryCount:raw.features.length-valid.length}};
 }else f=raw?.type==='Feature'?raw:{type:'Feature',properties:{},geometry:raw};
 if(!['Polygon','MultiPolygon'].includes(f?.geometry?.type)||!t.booleanValid(f)||!(t.area(f)>0))throw Error('Se requiere geometría poligonal válida WGS84.');
 const b=t.bbox(f);if(b.some(x=>!Number.isFinite(x))||b[0]<-180||b[2]>180||b[1]<-90||b[3]>90||b[2]-b[0]>=180)throw Error('Extensión WGS84 inválida');
 return f;
}
export function collection(raw){if(raw?.type!=='FeatureCollection'||!Array.isArray(raw.features))throw Error('Capa GeoJSON FeatureCollection requerida');return raw}
async function json(url,fetcher,signal){
 const r=await fetcher(url,signal?{signal}:{});
 if(!r.ok)throw Error('HTTP '+r.status);
 const p=await r.json();if(p.error)throw Error(p.error.message||'Error del servicio');return p;
}
export async function arcgis(layer,bbox,fetcher=fetch,{signal}={}){
 const query=layer.replace(/\/$/,'')+'/query?';const common={where:'1=1',geometry:bbox.join(','),geometryType:'esriGeometryEnvelope',inSR:'4326',spatialRel:'esriSpatialRelIntersects'};
 const ids=await json(query+new URLSearchParams({...common,returnIdsOnly:'true',f:'json'}),fetcher,signal);
 if(ids.exceededTransferLimit||!Array.isArray(ids.objectIds))throw Error('No se acreditó la lista completa de IDs');
 const all=[...new Set(ids.objectIds)];
 const features=[];
 for(let i=0;i<all.length;i+=100){const batch=all.slice(i,i+100);const p=collection(await json(query+new URLSearchParams({objectIds:batch.join(','),outFields:'*',returnGeometry:'true',outSR:'4326',f:'geojson'}),fetcher,signal));
 if(p.exceededTransferLimit||p.features.length!==batch.length)throw Error('Respuesta incompleta: no se calcula ausencia ni superficie');features.push(...p.features)}
 return {type:'FeatureCollection',features};
}
export function intersectReport(aoi,raw,t){
 const features=collection(raw).features,rows=[],clips=[];let other=0;const invalid=[];
 for(const [i,f] of features.entries()){
 if(!['Polygon','MultiPolygon'].includes(f.geometry?.type)){other++;continue}
 if(!t.booleanValid(f)){invalid.push(i+1);continue}
 const cut=t.intersect(t.featureCollection([aoi,f]));if(!cut)continue;
 const ha=t.area(cut)/10000;if(ha<=0)continue;clips.push(cut);rows.push({feature:i+1,ha,properties:f.properties||{}});
 }
 const combined=clips.length===1?clips[0]:clips.length?t.union(t.featureCollection(clips)):null;
 const aoiHa=t.area(aoi)/10000,ha=combined?t.area(combined)/10000:0;
 return {aoiHa,ha,percent:100*ha/aoiHa,rows,nonPolygonCount:other,invalidGeometryRecords:invalid,complete:invalid.length===0,clipped:t.featureCollection(clips),uniqueOverlap:combined};
}
export function distances(point,raw,t){return collection(raw).features.map((f,i)=>{
 const g=f.geometry;let km=null;
 if(g?.type==='Point')km=t.distance(point,f,{units:'kilometers'});
 else if(g?.type==='MultiPoint')km=Math.min(...g.coordinates.map(c=>t.distance(point,t.point(c),{units:'kilometers'})));
 else if(g?.type==='LineString')km=t.pointToLineDistance(point,f,{units:'kilometers'});
 else if(g?.type==='MultiLineString')km=Math.min(...g.coordinates.map(c=>t.pointToLineDistance(point,t.lineString(c),{units:'kilometers'})));
 else if(['Polygon','MultiPolygon'].includes(g?.type)){if(t.booleanPointInPolygon(point,f))km=0;else{const polys=g.type==='Polygon'?[g.coordinates]:g.coordinates;km=Math.min(...polys.flatMap(p=>p.map(r=>t.pointToLineDistance(point,t.lineString(r),{units:'kilometers'}))))}}
 return {feature:i+1,km:Number.isFinite(km)?km:null,properties:f.properties||{}};
 }).filter(x=>x.km!==null).sort((a,b)=>a.km-b.km)}
