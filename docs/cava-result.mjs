export const CAVA_URL="https://raw.githubusercontent.com/CarlosVargasM/DeltaX-ImpactModels/main/results/cava-sv05.json";
export const CAVA_EVIDENCE="https://github.com/CarlosVargasM/DeltaX-ImpactModels/blob/main/results/cava-sv05.json";
export function cavaRows(d,territory="SV-05"){
 if(d?.schema_version!==1||d.status!=="native_archive_analysis"||d.model!=="cava-python"||d.model_commit!=="1556c61c62e839a571bb03b4399126469451c30e"||d.territory!==territory||d.country!=="SV"||d.period_kind!=="historical_reference_cells"||d.execution?.verified_means!==16||!Array.isArray(d.records)||d.records.length!==2)return null;
 const out=[];
 for(const r of d.records){
  if(typeof r.cell!=="string"||typeof r.input_sha256!=="string"||!/^[a-f0-9]{64}$/.test(r.input_sha256))return null;
  for(const y of ["2025","2026"]){
   const p=r.years?.[y],t=p?.native_means?.T2M,w=p?.native_means?.PRECTOTCORR;
   if(!p||!Number.isFinite(t?.value)||t.unit!=="degC"||!Number.isFinite(w?.value)||w.unit!=="mm/day"||w.value<0||!((y==="2025"&&p.coverage==="full_year"&&p.days===365)||(y==="2026"&&p.coverage==="partial_year"&&p.days===120)))return null;
   out.push({cell:r.cell,year:y,days:p.days,temp:t.value,rain:w.value});
  }
 }
 return new Set(out.map(x=>x.cell)).size===2?out:null;
}
export async function loadCava(fetcher=fetch){
 const r=await fetcher(CAVA_URL,{cache:"no-store"});
 if(!r.ok)throw Error("CAVA HTTP "+r.status);
 const rows=cavaRows(await r.json());if(!rows)throw Error("Invalid CAVA result");
 return rows;
}
