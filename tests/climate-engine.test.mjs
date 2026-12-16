import test from 'node:test';import assert from 'node:assert/strict';import {toMonthly,monthlyReference,quantile,decodeNASA} from '../docs/climate-engine.mjs';
const rows=Array.from({length:31},(_,i)=>({date:'2020-01-'+String(i+1).padStart(2,'0'),rain:2,tmax:30,tmin:20,rh:70,wind:1,solar:15}));
test('monthly aggregation, incomplete months and duplicate dates',()=>{assert.equal(toMonthly(rows)[0].rain,62);assert.equal(toMonthly(rows)[0].tmax,30);assert.equal(toMonthly(rows.slice(1))[0].rain,null);assert.throws(()=>toMonthly([...rows,rows[0]]),/duplicada/)});
test('reference quantiles preserve historical sample and no invented interval',()=>{let a=Array.from({length:10},(_,i)=>({date:(2015+i)+'-01',rain:10+i}));assert.equal(quantile([1,2,3],.5),2);assert.equal(monthlyReference(a,'rain',1).p50,14.5);assert.equal(monthlyReference(a.slice(0,4),'rain',1),null)});
test('NASA missing fill not converted to zero',()=>{let p={properties:{parameter:{PRECTOTCORR:Object.fromEntries(rows.map((r,i)=>[r.date.replaceAll('-',''),i===0?-999:2]))}},header:{fill_value:-999}};assert.equal(decodeNASA(p)[0].rain,null)});

import {archivedSolar} from '../docs/power-solar.mjs';
import {test as routeTest} from 'node:test';
import assertRoute from 'node:assert/strict';
routeTest('solar archive only; no external fallback',async()=>{const q='https://power.larc.nasa.gov/api/temporal/daily/point?parameters=ALLSKY_SFC_SW_DWN&format=JSON';await assertRoute.rejects(archivedSolar(q,async()=>{throw Error('unexpected')},''),/no configurado/);let p=await archivedSolar(q,async(url,opt)=>{assertRoute.equal(url,'https://ee.example.invalid/api/satellite/nasa-power-solar');assertRoute.equal(opt.method,'POST');return {ok:true,json:async()=>({archive_source:'DeltaX-EarthEngine',payload:{test:true}})}},'https://ee.example.invalid/');assertRoute.equal(p.test,true)});
