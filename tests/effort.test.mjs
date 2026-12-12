import test from 'node:test';
import assert from 'node:assert/strict';
import {options, compare, locator} from '../web/effort-model.mjs';

const extra = {id:'new', months:[
  {month:'2021-01', hours:2, gear:{pots:2}},
  {month:'2022-02', hours:9, gear:{nets:9}},
  {month:'2023-01', hours:4, gear:{pots:4}},
  {month:'2023-02', hours:1, gear:{nets:0,pots:1}},
  {month:'2023-03', hours:3, gear:{nets:3}}
]};

test('Years and gears come from the selected region and duplicate years are repaired', () => {
  const state=options(extra,'2023','2023');
  assert.equal(state.right,'2022');
  assert.deepEqual(options(extra,'2021','2022').gears,['nets','pots']);
});
test('Matched hours exclude missing months from both sums, preserving measured zero', () => {
  const {months,sums,peak,matched}=compare(extra,'2023','2022','nets');
  assert.deepEqual(sums,[0,9]);
  assert.equal(matched,1);
  assert.equal(peak.number,'03');
  assert.deepEqual(months[0].values,[null,null]);
  assert.deepEqual(months[1].values,[0,9]);
  assert.equal(compare(extra,'2022','2021').matched,0);
  assert.deepEqual(compare(extra,'2021','2023').sums,[2,4]);
});
test('Locator maps only draw boxes fully in bounds', () => {
  assert.equal(locator([-65,42,-59,45]).side,'east');
  assert.equal(locator([-129,48.5,-125,51]).side,'west');
  assert.equal(locator([-150,42,-59,45]),null);
});
