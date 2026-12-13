// Deterministic production scenarios, not calibrated statistical forecasts.
function numeric(value,name,{optional=false,positive=false,integer=false}={}){
 if(value==null||String(value).trim()===''){if(optional)return null;throw Error('Falta '+name);}
 const n=Number(value);
 if(!Number.isFinite(n)||n<0||(positive&&n<=0)||(integer&&!Number.isSafeInteger(n)))throw Error('Valor inválido: '+name);
 return n;
}
function required(value,name){const s=String(value??'').trim();if(!s)throw Error('Falta '+name);return s;}
export function productionBands(input){
 const country=required(input.country,'país'),territory=required(input.territory,'territorio'),crop=required(input.crop,'cultivo'),period=required(input.period,'cosecha o período'),source=required(input.source,'fuente de rendimientos');
 if(!['El Salvador','República Dominicana','Perú','Panamá'].includes(country))throw Error('País no admitido');
 const area=numeric(input.area,'superficie',{positive:true});
 const mode=input.mode;
 if(!['plant','hectare'].includes(mode))throw Error('Base de rendimiento inválida');
 const low=numeric(input.low,'rendimiento mínimo'),mid=numeric(input.mid,'rendimiento promedio'),high=numeric(input.high,'rendimiento máximo');
 if(low>mid||mid>high)throw Error('El rendimiento debe cumplir mínimo ≤ promedio ≤ máximo');
 const rowSpacing=numeric(input.rowSpacing,'distancia entre hileras',{optional:true,positive:true});
 const plantSpacing=numeric(input.plantSpacing,'distancia entre plantas',{optional:true,positive:true});
 if((rowSpacing===null)!==(plantSpacing===null))throw Error('Completa ambas distancias');
 if(mode==='hectare'&&(rowSpacing!==null||String(input.plants??'').trim()!==''))throw Error('La modalidad por hectárea no utiliza número de plantas');
 const capacity=rowSpacing===null?null:Math.floor(area*10000/(rowSpacing*plantSpacing));
 const plants=mode==='plant'?numeric(input.plants,'plantas productivas',{optional:true,integer:true}):null;
 if(mode==='plant'&&plants===null&&capacity===null)throw Error('Indica plantas productivas o distancias de plantación');
 if(capacity!==null&&plants!==null&&plants>capacity)throw Error('Plantas declaradas superan la capacidad geométrica; revisa superficie y distancias');
 const factor=mode==='hectare'?area:(plants??capacity);
 const actual=numeric(input.actual,'producción observada',{optional:true});
 const actualSource=actual===null?null:required(input.actualSource,'fuente de producción observada');
 const price=numeric(input.price,'precio por kg',{optional:true});
 const currency=price===null?null:required(input.currency,'moneda').toUpperCase();
 if(currency!==null&&!['USD','DOP','PEN','PAB'].includes(currency))throw Error('Moneda no admitida');
 const bands=[low,mid,high].map((rate,i)=>({kind:['mínima','promedio','máxima'][i],rate,kg:rate*factor,income:price===null?null:rate*factor*price}));
 const [minimum,average,maximum]=bands.map(b=>b.kg);
 const theoreticalMaximum=capacity===null?null:capacity*high;
 if([minimum,average,maximum,theoreticalMaximum,...bands.map(b=>b.income),actual===null||price===null?null:actual*price].some(v=>v!==null&&!Number.isFinite(v)))throw Error('Resultado excede capacidad numérica');
 return {country,territory,crop,period,source,area,mode,plants,capacity,factor,bands,theoreticalMaximum,actual,actualSource,price,currency,
 actualIncome:actual===null||price===null?null:actual*price,
 actualPosition:actual===null?'Sin observación':actual<minimum?'Bajo mínimo':actual>maximum?'Sobre máximo':'Dentro de banda',
 deviationPct:actual===null||average===0?null:(actual-average)/average*100,
 actualYieldPerHa:actual===null?null:actual/area,
 basis:mode==='hectare'?'Superficie declarada':plants===null?'Capacidad geométrica teórica, no inventario real':'Plantas productivas declaradas'};
}
