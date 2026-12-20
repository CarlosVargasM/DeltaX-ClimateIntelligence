// Numerical check of pinned original Pyroscope modules; no fire data or forecasts.
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(process.argv[2]);
const upstream = require(path.join(root, 'pyroscope/event-metrics.js'));
const analysis = require(path.join(root, 'pyroscope/analysis-core.js'));
const h3 = require(path.join(root, 'pyroscope/vendor/stats/h3-js.umd.js'));
const cell = h3.latLngToCell(0, 0, 12); // arbitrary synthetic point
const rec = (source, frp, pixelAreaKm2) => ({source, frp, pixelAreaKm2, h3: cell, time: 600000, tLevel: 32});
const records = [rec('M', 100, 1), rec('M', 50, 1), rec('S', 30, .25), rec('M', -1, 1)];
const flux = upstream.localFlux(records, h3, {level: 9, intervalMs: 600000});
assert.equal(flux.points.length, 1);
assert.equal(flux.invalid, 1);
assert.equal(flux.nominal, 0);
assert.equal(flux.points[0].sources, 2);
assert.ok(Math.abs(flux.points[0].density - .0975) < 1e-12);
assert.equal(upstream.fluxDensity(records[3]), null);
const prepared = analysis.prepare(records, h3);
const power = analysis.observedPower(prepared.records, 9);
const modis = power.rows.find(x => x.source === 'M');
const viirs = power.rows.find(x => x.source === 'S');
assert.equal(modis.meanObservedFrpMW, 150);
assert.equal(viirs.meanObservedFrpMW, 30);
assert.equal(modis.invalidDetections, 1);
assert.equal(power.integratedEnergy, null);
const bins = upstream.binFlux(flux, 0, 1800000, 3);
assert.equal(bins[0].mean, null);
assert.equal(bins[2].mean, null);
assert.ok(Math.abs(bins[1].mean - .0975) < 1e-12);
console.log(JSON.stringify({
    input: 'synthetic', operational: false, records: records.length,
    valid_records: records.length - flux.invalid, invalid_records: flux.invalid,
    MODIS_observed_frp_MW: modis.meanObservedFrpMW,
    VIIRS_observed_frp_MW: viirs.meanObservedFrpMW,
    multisensor_flux_kW_m2: flux.points[0].density,
    missing_slots: bins.filter(b => b.mean === null).length,
    integrated_energy: power.integratedEnergy
}, null, 2));
