import test from 'node:test';import assert from 'node:assert/strict';import {arcgis,polygon,intersectReport} from '../territorial-geometry.mjs';
test('query uses exact ID batches and WGS84',async()=>{let calls=[];const f=async u=>{calls.push(new URL(u));return {ok:true,json:async()=>calls.length===1?{objectIds:[1,2]}:{type:'FeatureCollection',features:[{},{}]}}};assert.equal((await arcgis('https://example.org/0',[1,2,3,4],f)).features.length,2);assert.equal(calls[1].searchParams.get('objectIds'),'1,2');assert.equal(calls[1].searchParams.get('outSR'),'4326')});
test('incomplete response rejected',async()=>{let n=0;await assert.rejects(()=>arcgis('https://example.org/0',[1,2,3,4],async()=>({ok:true,json:async()=>++n===1?{objectIds:[1,2]}:{type:'FeatureCollection',features:[{}]}})),/incompleta/)});

test('retrieves more than ten thousand records without truncation',async()=>{const ids=Array.from({length:10001},(_,i)=>i+1);let calls=0;const f=async u=>{calls++;const q=new URL(u).searchParams;return {ok:true,json:async()=>q.has('returnIdsOnly')?{objectIds:ids}:{type:'FeatureCollection',features:q.get('objectIds').split(',').map(id=>({id:Number(id)}))}}};const result=await arcgis('https://example.org/0',[1,2,3,4],f);assert.equal(result.features.length,ids.length);assert.deepEqual(result.features.map(f=>f.id),ids);assert.equal(calls,102)});
test('caller cancellation is propagated to every request',async()=>{const signal=new AbortController().signal;let calls=0;await arcgis('https://example.org/0',[1,2,3,4],async(u,opts)=>{assert.equal(opts.signal,signal);return {ok:true,json:async()=>++calls===1?{objectIds:[1]}:{type:'FeatureCollection',features:[{}]}}},{signal});assert.equal(calls,2)});

test('multiple polygon records are passed to union and invalid records are reported',()=>{
 const a={type:'Feature',geometry:{type:'Polygon'},properties:{}},b={...a},bad={...a,bad:true};
 const t={booleanValid:f=>!f.bad,area:()=>10000,bbox:()=>[0,0,1,1],featureCollection:features=>({type:'FeatureCollection',features}),union:c=>{assert.equal(c.features.length,2);return {...a,geometry:{type:'MultiPolygon'}}},intersect:()=>a};
 const result=polygon(t.featureCollection([a,b,bad]),t);
 assert.equal(result.geometry.type,'MultiPolygon');assert.equal(result.properties.excludedGeometryCount,1);
 const report=intersectReport(a,t.featureCollection([a,b,bad]),t);
 assert.equal(report.rows.length,2);assert.deepEqual(report.invalidGeometryRecords,[3]);assert.equal(report.complete,false);
});
