// DeltaX independent screening from supplied numeric evidence. No upstream code/weights.
export const SCHEMA='deltax.climate-evidence.v1';
export const SOURCE='https://climateset.climate.copernicus.eu/user-guide';
export const attribution='Copernicus Climate Change Service (C3S), ECMWF and European Investment Bank (EIB); DeltaX independent implementation.';
export const projectMethods=Object.freeze({ClimateIntelligence:['climate','climate_report','compound','verification','grid','fire','flood','streamflow','catalogue'],Risk:['climate','climate_report','compound','fire','flood','grid'],NaturalResources:['climate','climate_report','flood','streamflow'],FinancialIntelligence:['climate','climate_report','compound','flood'],Meteorology:['climate','climate_report','verification','grid','compound'],Territory3D:['climate','climate_report','grid','flood'],CoffeeProbability:['climate','climate_report','compound'],FoodSecurity:['climate','climate_report','compound','flood'],ImpactModels:['climate','climate_report','flood','compound'],EarthEngine:['climate','climate_report','catalogue','flood'],Satellite:['fire','flood'],Insurance:['climate','climate_report','compound','fire','flood'],Forecast:['verification','grid','compound'],EarlyWarning:['grid','fire','compound','flood'],ClimateRisk:['climate','climate_report','compound','fire','flood']});
const countries=['SV','PE','DO','PA'];
const horizons=['2030s','2040s','2050s','2060s','2070s'];
const groups=['temperature','wind','water','solid_mass'];
const str=x=>typeof x==='string'&&x.trim().length>0;
const check=(cond,msg)=>{if(!cond)throw new Error(msg)};
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const obj=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const https=x=>{try{return new URL(x).protocol==='https:'}catch{return false}};
const iso=x=>{if(typeof x!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(x))return false;const d=new Date(x+'T00:00:00Z');return Number.isFinite(+d)&&d.toISOString().slice(0,10)===x};
function context(d){check(obj(d),'Se requiere un objeto JSON');check(countries.includes(d.country),'País fuera del alcance: SV, PE, DO, PA');check(str(d.territory),'ID territorial requerido');check(['synthetic','projected','observed','mixed'].includes(d.kind),'Procedencia inválida');check(str(d.source)&&https(d.source),'URL HTTPS de la fuente requerida');check(iso(d.as_of),'Fecha de evidencia YYYY-MM-DD requerida');return {country:d.country,territory:d.territory,kind:d.kind,source:d.source,as_of:d.as_of};}
const pct=(n,d)=>d?100*n/d:null;
/** The guideline describes agreement and internal variability thresholds. Here the input contains one prescreened vote per model; no bias correction or climatological significance is inferred. */
export function screenHazard(h){check(obj(h)&&str(h.hazard)&&groups.includes(h.group)&&str(h.indicator)&&str(h.unit),'Identificación de amenaza, grupo, indicador y unidad requeridos');check(typeof h.sensitive==='boolean','Sensibilidad sectorial explícita requerida');const base={hazard:h.hazard,group:h.group,indicator:h.indicator,unit:h.unit};if(!h.sensitive)return {...base,status:'sector_not_sensitive',model_count:0,variability_pct:null,direction_pct:null,direction:null};check(Array.isArray(h.models),'Lista de modelos requerida');const ids=new Set();for(const m of h.models){check(obj(m)&&str(m.model)&&!ids.has(m.model),'Identificador de modelo único requerido');ids.add(m.model);check(['increase','decrease','unchanged'].includes(m.direction)&&typeof m.exceeds_variability==='boolean','Voto de modelo incompleto o inválido');check(m.direction!=='unchanged'||!m.exceeds_variability,'Sin cambio no puede superar variabilidad');}
const n=h.models.length; if(n<3)return {...base,status:'insufficient_data',model_count:n,variability_pct:null,direction_pct:null,direction:null};const up=h.models.filter(m=>m.direction==='increase').length,down=h.models.filter(m=>m.direction==='decrease').length,significant=h.models.filter(m=>m.exceeds_variability).length;const v=pct(significant,n),a=pct(Math.max(up,down),n);const direction=a>=80?(up>down?'increase':'decrease'):null;return {...base,status:v>=66?(direction?'robust_change':'conflicting_change'):(direction?'direction_agreement':'no_clear_signal'),model_count:n,variability_pct:v,direction_pct:a,direction};}
export function climateScreen(d){const c=context(d);check(['projected','synthetic'].includes(c.kind),'ClimateSET requiere evidencia proyectada o sintética');check(str(d.sector),'Sector requerido');check(horizons.includes(d.horizon),'Horizonte climático no admitido');check(str(d.scenario),'Escenario del ensemble requerido');check(d.reference_period==='1991-2020','Referencia esperada 1991-2020');check(finite(d.resolution_km)&&d.resolution_km>0,'Resolución positiva requerida');check(Array.isArray(d.hazards)&&d.hazards.length>0&&d.hazards.length<=200,'Entre 1 y 200 amenazas');const ids=new Set();for(const h of d.hazards){const id=JSON.stringify([h?.hazard,h?.indicator]);check(!ids.has(id),'Indicador repetido');ids.add(id);}return {schema:SCHEMA,method:'climate',...c,sector:d.sector,horizon:d.horizon,scenario:d.scenario,reference_period:d.reference_period,resolution_km:d.resolution_km,methodology:SOURCE,attribution,results:d.hazards.map(screenHazard),limitation:'Cribado DeltaX inspirado en ClimateSET; no reproduce toda la metodología, no es probabilidad de daño ni certificación. No clear signal no significa ausencia de riesgo.'};}
/** Normalize a supplied ClimateSET screening report; never infer a missing hazard or recalculate the source classifications. */
export function climateReport(d){
  const c=context(d);
  check(['projected','synthetic'].includes(c.kind),'El informe es proyectado o sintético, no observado');
  if(c.kind==='projected'){
    const url=new URL(c.source);
    check(url.hostname==='climateset.climate.copernicus.eu'&&url.pathname.startsWith('/hazard/check')&&(url.pathname==='/hazard/check'||url.pathname.startsWith('/hazard/check/')),'URL del cribado oficial de ClimateSET requerida');
  }
  check(str(d.report_reference)&&str(d.sector),'Referencia de informe y sector requeridos');
  check(Number.isInteger(d.lifespan_end_year)&&d.lifespan_end_year>=Number(c.as_of.slice(0,4))&&d.lifespan_end_year<=2100,'Año de fin de vida útil inválido');
  check(d.reference_period==='1991-2020'&&d.domain==='global'&&d.resolution_km===100,'Dominio global y resolución aproximada de 100 km requeridos');
  check(obj(d.location)&&str(d.location.label)&&finite(d.location.latitude)&&Math.abs(d.location.latitude)<=90&&finite(d.location.longitude)&&Math.abs(d.location.longitude)<=180,'Punto de consulta geográfico requerido');
  check(d.scenario===undefined||d.scenario===null||str(d.scenario),'Escenario inválido');
  check(Array.isArray(d.hazards)&&d.hazards.length>0&&d.hazards.length<=200,'Informe sin amenazas o demasiado extenso');
  const statuses=['robust_change','direction_agreement','conflicting_change','no_clear_signal','insufficient_data','sector_not_sensitive'],seen=new Set();
  const results=d.hazards.map(h=>{
    check(obj(h)&&str(h.hazard)&&groups.includes(h.group)&&statuses.includes(h.status),'Amenaza, grupo y categoría del informe requeridos');
    check(h.indicator===undefined||h.indicator===null||str(h.indicator),'Indicador inválido');
    const key=JSON.stringify([h.group,h.hazard,h.indicator??null]);check(!seen.has(key),'Amenaza o indicador repetido');seen.add(key);
    const directional=['robust_change','direction_agreement'].includes(h.status);
    check(directional?['increase','decrease'].includes(h.direction):h.direction===null,'Dirección incoherente con la categoría del informe');
    return {hazard:h.hazard,group:h.group,indicator:h.indicator??null,status:h.status,direction:h.direction,flagged:statuses.slice(0,3).includes(h.status)};
  });
  return {schema:SCHEMA,method:'climate_report',...c,report_reference:d.report_reference,sector:d.sector,lifespan_end_year:d.lifespan_end_year,reference_period:d.reference_period,domain:d.domain,resolution_km:d.resolution_km,location:{label:d.location.label,latitude:d.location.latitude,longitude:d.location.longitude},scenario:d.scenario??null,methodology:SOURCE,attribution:'Copernicus Climate Change Service (C3S), ECMWF y Banco Europeo de Inversiones (EIB). Categorías aportadas y normalizadas por DeltaX.',verification_status:'provided_not_authenticated',results,limitation:'Transcripción normalizada aportada por el usuario; se comprueba la estructura, no se autentica el documento ni se consulta el servicio. Sin recálculo, porcentajes de modelos ni categorías añadidas. Aproximadamente 100 km, no diagnóstico parcelario; ausencia de señal no equivale a ausencia de riesgo.'};
}
/** Spatial snapshot and temporally aggregated data have deliberately different units. */
export function floodSummary(d){
  const c=context(d);check(['observed','synthetic'].includes(c.kind),'Se requieren observaciones o simulación');
  check(['VIIRS','MODIS','GFM'].includes(d.sensor),'Sensor Atlantis inválido');check(iso(d.date),'Fecha de observación requerida');
  const basis=d.fraction_basis;check(['spatial_area_fraction','observation_frequency','temporal_mean_spatial_fraction'].includes(basis),'Base explícita de la fracción requerida (espacial, frecuencia, o media temporal)');
  const first=d.window_start??d.date,last=d.window_end??d.date;
  check(iso(first)&&iso(last)&&first<=last&&last===d.date&&last<=c.as_of&&(+new Date(last)-+new Date(first))/86400000<90,'Ventana de observación inválida');
  check(basis!=='spatial_area_fraction'||first===last,'Una fracción espacial exige una sola fecha');
  check(basis!=='temporal_mean_spatial_fraction'||first<last,'Una media temporal requiere varias fechas');
  if(d.dates!==undefined){check(Array.isArray(d.dates)&&d.dates.length>0&&d.dates.length<=90&&d.dates.every((v,i)=>iso(v)&&(i===0||v>d.dates[i-1]))&&d.dates[0]===first&&d.dates.at(-1)===last,'Fechas de observación inválidas');}
  check(Array.isArray(d.cells)&&d.cells.length>0&&d.cells.length<=50000,'Sin celdas numéricas');
  const ids=new Set();let observed=0,weighted=0,total=0;
  for(const x of d.cells){check(obj(x)&&str(x.id)&&!ids.has(x.id),'Identificador de celda único requerido');ids.add(x.id);check(finite(x.area_ha)&&x.area_ha>0,'Área de intersección positiva requerida');check(x.flood_fraction===null||(finite(x.flood_fraction)&&x.flood_fraction>=0&&x.flood_fraction<=1),'Fracción 0–1 o null');
    if(x.valid_observations!==undefined){check(Number.isInteger(x.valid_observations)&&x.valid_observations>=0&&(!d.dates||x.valid_observations<=d.dates.length)&&(x.valid_observations===0)===(x.flood_fraction===null),'Conteo de observaciones inconsistente');}
    total+=x.area_ha;if(x.flood_fraction!==null){observed+=x.area_ha;weighted+=x.area_ha*x.flood_fraction;}
  }
  const spatial=basis==='spatial_area_fraction';
  return {schema:SCHEMA,method:'flood',...c,sensor:d.sensor,date:d.date,window_start:first,window_end:last,fraction_basis:basis,source_method:'Atlantis numeric evidence (DeltaX adapter)',aggregation:d.aggregation??null,total_ha:total,observed_ha:observed,unknown_ha:total-observed,flooded_observed_ha:spatial&&observed?weighted:null,coverage_pct:pct(observed,total),flood_pct_of_observed:spatial?pct(weighted,observed):null,area_weighted_fraction_pct:!spatial?pct(weighted,observed):null,limitation:spatial?'Observación parcial de una fecha, solo si la fracción abarca la intersección territorial. No sumar sensores ni fechas. Null no equivale a tierra seca.':'Media de fracciones por celda, ponderada por área con al menos una observación. No equivale a superficie inundada, probabilidad futura ni frecuencia agrupada de todas las adquisiciones. No sumar fechas ni sensores; null no equivale a cero.'};
}
// Consume previously executed Code for Earth outputs without duplicating the Python engine.
export function importEvidence(d){const c=context(d);check(['verification','compound','grid','fire','streamflow','catalogue'].includes(d.method),'Método Code for Earth no admitido');check(obj(d.output),'Resultado del motor previo requerido');let r=d.output.result??d.output;const nonneg=x=>finite(x)&&x>=0;const count=x=>Number.isInteger(x)&&x>=0;
if(d.method==='verification')check(obj(r)&&count(r.matched)&&count(r.missing)&&[r.mae,r.rmse].every(v=>v===null||nonneg(v))&&(r.bias===null||finite(r.bias)),'Estructura de verificación inválida');
if(d.method==='compound')check(obj(r)&&Array.isArray(r.triggered)&&Array.isArray(r.missing)&&['incomplete','compound','not_compound'].includes(r.status)&&r.causal_attribution===false,'Cribado de eventos compuesto inválido');
if(d.method==='grid')check(obj(r)&&Array.isArray(r.events)&&count(r.missing_cells),'Resultado espacial inválido');
if(d.method==='fire')check(Array.isArray(r)&&r.every(x=>obj(x)&&Array.isArray(x.detection_ids)&&count(x.detections)&&x.detections===x.detection_ids.length&&(x.max_frp_mw===null||nonneg(x.max_frp_mw))),'Agrupamiento de focos inválido');
if(d.method==='streamflow')check(obj(r)&&r.status==='screening_not_diagnosis'&&count(r.days)&&r.days<=90&&count(r.nonmissing)&&r.nonmissing<=r.days&&Array.isArray(r.summary),'Resultado TriHydrA Layer 1 inválido');
if(d.method==='catalogue')check(obj(r)&&r.status==='catalogue_only'&&Array.isArray(r.results)&&r.results.every(x=>str(x.id)&&str(x.title)&&str(x.service)),'Resultado GeoBridge inválido');
return {schema:SCHEMA,method:d.method,...c,results:r,limitation:'Importación de resultados aportados de motores previamente ejecutados; se valida estructura, no autenticidad ni calidad científica.'};}
export function evaluate(d){if(d?.method==='climate')return climateScreen(d);if(d?.method==='climate_report')return climateReport(d);if(d?.method==='flood')return floodSummary(d);return importEvidence(d);}
