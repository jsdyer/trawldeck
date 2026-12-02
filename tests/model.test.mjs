import test from "node:test";
import assert from "node:assert/strict";
import {catchOrder, filteredTows, coordinates, formatNumber, withUnit, taxonName} from "../web/model.mjs";

test("zero mass, missing measurements and small positive values stay distinct", () => {
  assert.equal(formatNumber(null),"Not recorded");
  assert.equal(withUnit(0,"°C"),"0 °C");
  assert.notEqual(formatNumber(0.0000728),"0");
  const rows = [[1,null,2],[2,0,0],[3,1,null]];
  assert.deepEqual(catchOrder(rows,{}).map(row=>row[0]),[3,2,1]);
  assert.equal(rows[0][0],1);
});
test("a newly added taxon with a zero catch is selectable", () => {
  const tows = [{id:"a",catch:[[99999,0,null]]},{id:"b",catch:[]}];
  assert.deepEqual(filteredTows(tows,"99999"),[tows[0]]);
  assert.equal(filteredTows(tows,""),tows);
  assert.equal(taxonName({"99999":[null,"Testus"]},99999),"Testus");
});
test("north-west and south-east survey chart bounds map to box corners", () => {
  assert.deepEqual(coordinates({lon:-69,lat:47.7}),[0,0]);
  assert.ok(Math.abs(coordinates({lon:-56.6,lat:41.65})[1]-500)<1e-6);
});
