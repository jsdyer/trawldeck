import {catchOrder, coordinates, dateLabel, filteredTows, formatNumber, taxonName, withUnit} from "./model.mjs";

const $ = (id) => document.getElementById(id);
const root = new URL("./", import.meta.url);
const state = {index: null, tows: [], visible: [], selected: null, pending: 0};
const request = new URLSearchParams(location.search);

function option(value, label) {
  return new Option(label, value);
}

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function svg(tag, attrs) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
  return el;
}

async function data(name) {
  const r = await fetch(new URL("data/" + name + ".json", root));
  if (!r.ok) throw new Error("Survey file unavailable");
  return r.json();
}

function linkFor(tow) {
  const url = new URL("./",root);
  url.searchParams.set("year",tow.day.slice(0,4));
  url.searchParams.set("tow",tow.id);
  if ($("taxon").value) url.searchParams.set("taxon",$("taxon").value);
  return url;
}

function catchTable(tow) {
  const taxa = state.index.taxa;
  const rows = catchOrder(tow.catch, taxa);
  const fragment = document.createDocumentFragment();
  for (const [code, kg, pieces] of rows) {
    const tr = node("tr");
    const name = node("td", taxonName(taxa,code));
    const scientific = taxa[code][1];
    if (scientific && scientific !== name.textContent) name.append(node("small", scientific));
    tr.append(name,node("td",formatNumber(kg)),node("td",formatNumber(pieces)));
    fragment.append(tr);
  }
  if (!rows.length) {
    const tr = node("tr"), td = node("td","No identified catch entries in the published table for this tow.");
    td.colSpan = 3;
    tr.append(td);
    fragment.append(tr);
  }
  $("rows").replaceChildren(fragment);
  const bars = $("bars");
  bars.replaceChildren();
  const measured = rows.filter(row => row[1] != null).slice(0,5);
  for (const [code,kg] of measured) {
    const item = node("li"), track = node("span",null,"bar"), fill = node("b");
    fill.style.width = (measured[0][1] ? 100 * kg / measured[0][1] : 0) + "%";
    track.setAttribute("aria-hidden","true");
    track.append(fill);
    item.append(node("span",taxonName(taxa,code)),node("span",formatNumber(kg)),track);
    bars.append(item);
  }
  if (!measured.length) bars.append(node("li","No identified catch weights recorded."));
  $("catch-count").textContent = rows.length + (rows.length === 1 ? " catch entry" : " catch entries");
}

function selectTow(id, updateLocation) {
  const tow = state.visible.find(item => item.id === id) || state.visible[0];
  if (!tow) return;
  state.selected = tow;
  $("tow").value = tow.id;
  $("day").textContent = dateLabel(tow.day);
  $("coordinates").textContent = Math.abs(tow.lat).toFixed(3) + "° N  ·  " + Math.abs(tow.lon).toFixed(3) + "° W  ·  Stratum " + tow.stratum;
  for (const [key,unit] of [["depth","m"],["duration","min"],["distance","nmi"]]) $(key).textContent = withUnit(tow[key], unit);
  $("gear").textContent = tow.gear && tow.gear !== "NA" ? tow.gear : "Gear not recorded";
  $("temperatures").textContent = "Surface " + withUnit(tow.surface,"°C") + "  ·  Bottom " + withUnit(tow.bottom,"°C");
  $("table-id").textContent = tow.id;
  const link = linkFor(tow);
  $("share").hidden = false;
  $("share").href = link;
  if (updateLocation) history.replaceState(null,"",link);
  const [cx,cy] = coordinates(tow);
  $("selected-dot").replaceChildren(
    svg("circle",{cx,cy,r:10,fill:"none",stroke:"#ffb66a","stroke-width":2.5}),
    svg("circle",{cx,cy,r:4.2,fill:"#ffbb73",stroke:"#102e39","stroke-width":1.5})
  );
  catchTable(tow);
}

function showTows(id, updateLocation) {
  state.visible = filteredTows(state.tows,$("taxon").value);
  const dots = document.createDocumentFragment(), picks = [];
  for (const tow of state.visible) {
    const [cx,cy] = coordinates(tow);
    const dot = svg("circle",{cx,cy,r:3.6,fill:"#b4ebdc",stroke:"#183e4b","stroke-width":0.7});
    dots.append(dot);
    picks.push(option(tow.id,tow.id + " · " + tow.day));
  }
  $("dots").replaceChildren(dots);
  $("tow").replaceChildren(...picks);
  $("count").textContent = state.visible.length + " of " + state.tows.length + " tows";
  $("status").textContent = "Showing " + state.visible.length + " research tow starts from " + $("year").value + ".";
  selectTow(id,updateLocation);
}

async function yearChange(year, id, code = "", updateLocation = true) {
  const ticket = ++state.pending;
  $("tow").disabled = $("taxon").disabled = true;
  $("status").textContent = "Loading " + year + " survey records…";
  try {
    const rows = await data(year);
    if (state.pending !== ticket) return;
    state.tows = rows;
    const present = new Set(rows.flatMap(tow => tow.catch.map(row => row[0])));
    const sorted = [...present].sort((a,b) => taxonName(state.index.taxa,a).localeCompare(taxonName(state.index.taxa,b)));
    $("taxon").replaceChildren(option("","All recorded taxa"),...sorted.map(value => option(value,taxonName(state.index.taxa,value))));
    if (code && present.has(Number(code))) $("taxon").value = code;
    $("tow").disabled = $("taxon").disabled = false;
    showTows(id,updateLocation);
  } catch {
    if (state.pending !== ticket) return;
    if (state.selected) {
      $("year").value = state.selected.day.slice(0,4);
      $("tow").disabled = $("taxon").disabled = false;
    }
    $("status").textContent = "This year could not be loaded. Try selecting it again or open a survey tow log below.";
  }
}

$("year").addEventListener("change",() => yearChange($("year").value, null, $("taxon").value));
$("taxon").addEventListener("change",() => showTows(state.selected?.id,true));
$("tow").addEventListener("change",() => selectTow($("tow").value,true));
$("map").addEventListener("click",e => {
  if ($("tow").disabled) return;
  const p = new DOMPoint(e.clientX,e.clientY).matrixTransform($("map").getScreenCTM().inverse());
  let nearest = null, radius = 16;
  for (const tow of state.visible) {
    const [x,y] = coordinates(tow), d = Math.hypot(p.x-x,p.y-y);
    if (d < radius) { radius = d; nearest = tow; }
  }
  if (nearest) selectTow(nearest.id,true);
});

try {
  state.index = await data("index");
  const years = state.index.years.map(String);
  $("year").replaceChildren(...[...years].reverse().map(year => option(year,year)));
  const start = state.index.default;
  const firstYear = start.match(/^[A-Z]+(\d{4})/)?.[1] || years[0];
  const year = years.includes(request.get("year")) ? request.get("year") : firstYear;
  $("year").value = year;
  $("year").disabled = false;
  await yearChange(year, request.get("tow") || start, request.get("taxon"), false);
} catch {
  $("status").textContent = "The survey index could not be loaded. Reload the page or open a survey tow log below.";
}
