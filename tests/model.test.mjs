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

import {entry,largestTow,radius,share} from "../web/model.mjs";
test("weight sizing stays within the map scale and only ranks positive weights for the chosen code",()=>{
  const tows = [{catch:[[1,null,8],[2,800,1]]},{catch:[[1,0,1]]},{catch:[[1,12,3]]}];
  assert.equal(entry(tows[0],"1")[1],null);
  assert.equal(largestTow(tows,"1"),tows[2]);
  assert.equal(largestTow(tows.slice(0,2),"1"),null);
  assert.equal(radius(null,12),3.6);
  assert.equal(radius(3,12),7.5);
  assert.equal(radius(12,12),15);
});
test("an unlisted code has no positive tows, and the denominator includes the entire survey",()=>{
  assert.equal(share({total:4,positive:1,entries:2}),25);
  assert.equal(share({total:4}),0);
  assert.equal(share({total:0}),null);
});

import {catchPair, pairMeasures, weightTies, nextSwitch, switchesLead} from "../web/model.mjs";
import {readFileSync} from "node:fs";
const lookup=(year,id)=>JSON.parse(readFileSync(new URL("../web/data/"+year+".json",import.meta.url))).find(tow=>tow.id===id);
test("squid and lobster reverse without dropping other catch rows",()=>{
  const tow=lookup(2020,"NED2020025-67");
  const pair=catchPair(tow);
  assert.deepEqual(pair,[[4511,19.75,234],[2550,54.79,41]]);
  assert.equal(pairMeasures(pair,"kg").winner,1);
  assert.equal(pairMeasures(pair,"pieces").winner,0);
  assert.equal(pairMeasures(pair,"pieces").percent,23400/275);
  assert.equal(tow.catch.length,15);
  assert.equal(switchesLead(pair),true);
});
test("catch pairing honours requests and excludes only non-positive or missing measurements",()=>{
  const tow={id:"a",catch:[[2,1,4],[3,2,3],[1,3,1],[8,null,9],[9,0,87],[10,9,null],[11,4,0]]};
  assert.deepEqual(catchPair(tow,"3.1"),[[3,2,3],[1,3,1]]);
  for(const v of ["2.2","2.999","-1.1","2.9","1.11","bad"]) assert.deepEqual(catchPair(tow,v),[[2,1,4],[1,3,1]]);
  const empty={id:"b",catch:[[99,0.3,1]]}, tied={id:"c",catch:[[1,3,1],[2,3,0.5]]};
  assert.equal(nextSwitch([empty,tow,tied],"a"),null);
  assert.equal(nextSwitch([empty,tow,tied],"c"),tow);
  assert.deepEqual(catchPair(empty),[]);
  assert.equal(pairMeasures(catchPair(tied),"kg").winner,null);
});
test("1993 has five distinct exact matches with differing counts, including the three 4 kg pairs",()=>{
  const tow=lookup(1993,"NED1993190-37");
  const pairs=weightTies(tow);
  assert.equal(pairs.length,5);
  assert.deepEqual(pairs[0],[[60,8,34],[30,8,1]]);
  assert.deepEqual(pairs.at(-1),[[40,2,22],[10,2,1]]);
  assert.deepEqual(weightTies({catch:[...tow.catch].reverse()}),pairs);
  assert.deepEqual(weightTies({catch:[[1,0.0011,1],[2,0.0012,2],[3,0.0012,2]]}),[]);
});
