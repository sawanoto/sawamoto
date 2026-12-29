const assert = require('node:assert/strict');
const plan = require('../assets/road-tours.js');
const settings = {pedestrian:8, bicycle:15, limit:120, reserve:10, stay:10};
const matrix = rows => rows.map(row => row.map(n => n ? [n] : null));
const legs = {
  pedestrian: matrix([[0,4000,4000,18000],[4000,0,4000,0],[4000,5000,0,0],[18000,0,0,0]]),
  bicycle: matrix([[0,6000,10000,18000],[6000,0,10000,0],[10000,12000,0,0],[18000,0,0,0]])
};
const run = plan([1,2,3],['pedestrian'],legs,settings);
assert.deepEqual(run.overtime,[3]);
assert.equal(run.trips.length,1);
assert.equal(run.trips[0].total,120);
assert.equal(run.meters,12000);
assert.equal(plan([1,2],['pedestrian'],legs,{...settings,reserve:11}).trips.length,2);
assert.equal(plan([1,2],['bicycle'],legs,settings).trips.length,2);
assert.equal(plan([1,2],Object.keys(legs),legs,settings).meters,12000);
assert.deepEqual(plan([],['bicycle'],legs,settings).trips,[]);
legs.pedestrian[2][0] = null;
assert.deepEqual(plan([2],['pedestrian'],legs,settings).missing,[2]);
const mixed = plan([1,2],Object.keys(legs),legs,settings);
assert.deepEqual(mixed.trips.flatMap(t => t.order).sort(),[1,2]);
assert.deepEqual(mixed.trips.map(t => t.mode),['pedestrian','bicycle']);
