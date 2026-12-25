import test from 'node:test';import assert from 'node:assert/strict';
import {loadMaster,context,GEOMETRY_URL} from '../docs/cooperative-context.mjs';
// Test fixtures only: a cooperative with its own reference and sites that only have a polygon.
const ring=[[0,0],[4,0],[4,4],[0,4],[0,0]],hole=[[1,1],[3,1],[3,3],[1,3],[1,1]];
const master=[{id:'T-SV',name:'Cooperativa',country:'SV',reported_area_ha:2},
  {id:'T-PA',name:'Sitio',country:'PA',reported_area_ha:null,entity_type:'monitoring_site'},
  {id:'T-PA2',name:'Sitio sin geometría',country:'PA',reported_area_ha:1,entity_type:'monitoring_site'}];
const geometry={cooperatives:{'T-SV':{cooperative_id:'T-SV',target_ha:2,reference:{lat:13,lon:-88}}},
  additional_sites:{'T-PA':{territory_id:'T-PA',country:'PA',area_ha:null,geometry:{type:'Polygon',coordinates:[ring,hole]}}}};
const fetcher=async url=>({ok:true,json:async()=>structuredClone(url===GEOMETRY_URL?geometry:master)});
test('every territory of the master is offered, whatever its country',async()=>{
  assert.deepEqual((await loadMaster(fetcher)).map(r=>r.id),['T-SV','T-PA','T-PA2']);
});
test('a site without reference uses a point inside its polygon, outside the holes',async()=>{
  const rows=await loadMaster(fetcher),p=context(rows[1]);
  assert.ok(p.lat>0&&p.lat<4&&p.lon>0&&p.lon<4);
  assert.ok(!(p.lat>1&&p.lat<3&&p.lon>1&&p.lon<3));
  assert.equal(rows[1].reference.source,'derived_from_master_geometry');
  assert.deepEqual([context(rows[0]).lat,context(rows[0]).lon],[13,-88]);
});
test('no coordinate is invented when the master has no geometry',async()=>{
  const p=context((await loadMaster(fetcher))[2]);
  assert.equal(p.lat,null);assert.equal(p.lon,null);
});
