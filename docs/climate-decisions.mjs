import {evaluateRule} from './modules/early-warning/anticipatory-rule.mjs';
import {classify,inform} from './modules/risk/institutional-engine.mjs';
export function evaluateDecisions(records,now=new Date()){
 return (Array.isArray(records)?records:[]).map(r=>{
  try{
   if(!r||typeof r.source!=='string'||!r.source.trim()||typeof r.territory!=='string'||!r.territory.trim())throw Error('Sin procedencia o territorio');
   if(r.kind==='anticipatory')return {record:r,result:evaluateRule(r,now)};
   if(r.kind==='risk'){if(!r.frequencySource||!r.severitySource)throw Error('Sin evidencia de probabilidad e impacto');return {record:r,result:classify(r.method,r.frequency,r.severity)}}
   if(r.kind==='inform'){if(!r.dimensionSources||!['hazard','vulnerability','coping'].every(k=>typeof r.dimensionSources[k]==='string'&&r.dimensionSources[k].trim()))throw Error('Sin fuentes de dimensiones');return {record:r,result:{level:inform(r.hazard,r.vulnerability,r.coping)}}}
   throw Error('Tipo no admitido');
  }catch(e){return {record:r,error:e.message}}
 });
}
