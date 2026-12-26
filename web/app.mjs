import {entry, largestTow, radius, share, catchOrder, coordinates, dateLabel, filteredTows, formatNumber, taxonName, withUnit} from "./model.mjs?v=3";
import {comparison} from "./weigh.mjs";

const $ = (id) => document.getElementById(id);
const root = new URL("./", import.meta.url);
const state = {index: null, tows: [], visible: [], selected: null, loadedYear: null, pending: 0};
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

const scales=comparison({
  nameFor,
  onTow:id=>selectTow(id,true),
  onChange:()=>shareTow(state.selected,true)
});

function shareTow(tow,updateLocation) {
  const link=linkFor(tow);
  $("share").hidden=false;
  $("share").href=$("net-share").href=link;
  if (updateLocation) history.replaceState(null,"",link);
}

function linkFor(tow) {
  const url = new URL("./",root);
  url.searchParams.set("year",tow.day.slice(0,4));
  url.searchParams.set("tow",tow.id);
  if ($("taxon").value) url.searchParams.set("taxon",$("taxon").value);
  scales.append(url);
  return url;
}

function nameFor(code) {
  const label = {"10":"Atlantic cod","30":"Atlantic halibut","60":"Atlantic herring","6611":"Common sea cucumber"}[code];
  return label || taxonName(state.index.taxa,code);
}

function choose(code) {
  if ($("year").disabled) return;
  $("taxon").value = code;
  showTows(null,true);
}

function button(label, action, cls) {
  const b = node("button",label,cls);
  b.type = "button";
  b.addEventListener("click",action);
  return b;
}

const histories = new Map();
const pct = row => share(row) == null ? "—" : share(row).toFixed(1)+"%";

function drawHistory(series, code) {
  const year = Number(state.loadedYear);
  const current = series.find(r=>r.year===year);
  if (!current || current.total !== state.tows.length || (current.entries || 0) !== state.visible.length)
    throw new Error("Survey editions differ");
  const positive = current.positive || 0;
  $("insight").replaceChildren(node("strong",year+" · "+positive+" of "+current.total+" tows ("+pct(current)+")"),
    node("br"),"A tow counts here when the crew reported a positive weight or count for "+nameFor(code)+".");
  const smallest = series.reduce((a,b)=>a.total<=b.total?a:b);
  $("coverage-warning").textContent = "Watch the sample size. In "+smallest.year+" the archive has only "+smallest.total+
    " tows, compared with "+series.at(-1).total+" in "+series.at(-1).year+".";
  const extra = state.visible.length - positive;
  if (extra) $("insight").append(" Another "+extra+(extra===1?" tow has":" tows have")+" an entry without either positive measurement.");
  if (!current.entries) {
    $("insight").append(" No entry for this code appears that summer.");
    const latest = [...series].reverse().find(r=>r.entries);
    if (latest) $("next-match").append(button("See "+latest.entries+" matching "+(latest.entries===1?"tow":"tows")+" in "+latest.year,
      ()=>yearChange(String(latest.year),null,code)));
  }
  const ceiling = [1,2,5,10,20,40,60,80,100].find(n => series.every(r => share(r)<=n));
  $("scale").replaceChildren(...[0,.5,1].map(at=>{
    const tick = node("span");
    tick.style.bottom = 100*at+"%";
    tick.append(node("b",ceiling*at+"%"));
    return tick;
  }));
  const active = document.activeElement;
  const restore = $("summers").contains(active);
  const restoreRow = $("annual").contains(active);
  const bars = [], rows = [];
  for (const [i,r] of series.entries()) {
    const label = r.year+" · "+(r.positive||0)+" of "+r.total+" tows ("+pct(r)+")";
    const open = () => yearChange(String(r.year),null,code);
    const b = button(null,open);
    b.title = label;
    b.setAttribute("aria-label",label);
    b.setAttribute("aria-pressed",String(r.year===year));
    b.tabIndex = r.year===year ? 0 : -1;
    b.addEventListener("keydown",e=>{
      const next = {ArrowLeft:i-1, ArrowRight:i+1, Home:0, End:series.length-1}[e.key];
      if (!Number.isInteger(next)) return;
      e.preventDefault();
      bars[next]?.focus();
      bars[next]?.click();
    });
    const bar = node("span");
    bar.style.height = 100*share(r)/ceiling+"%";
    b.append(bar);
    bars.push(b);
    const tr = node("tr",null,r.year===year?"highlight":"");
    const cell = node("th");
    cell.scope = "row";
    cell.append(button(r.year,open,"link"));
    tr.append(cell,node("td",r.positive||0),node("td",r.total),node("td",pct(r)));
    rows.push(tr);
  }
  $("summers").replaceChildren(...bars);
  $("ticks").replaceChildren(...[series[0],series[Math.floor(series.length/2)],series.at(-1)].map(r=>node("span",r.year)));
  $("annual").replaceChildren(...rows);
  const record = series.reduce((a,b)=>(b.largest||0)>(a?.largest||0)?b:a,null);
  $("best").replaceChildren();
  if (current.largest) $("best").append(button("Largest in "+year+" · "+withUnit(current.largest,"kg"),()=>{
    selectTow(current.tow,true);
    $("log").scrollIntoView();
    $("tow").focus({preventScroll:true});
  }));
  if (record && record.year!==year) $("best").append(button("Largest across all summers · "+withUnit(record.largest,"kg")+" in "+record.year,
    ()=>yearChange(String(record.year),record.tow,code)));
  if (record) $("best").prepend(node("strong","Open the largest reported weight in one tow"));
  else $("best").append("No positive weights for this code. Some crews recorded counts only.");
  $("timeline").hidden = false;
  if (restore) $("summers").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
  if (restoreRow) $("annual").querySelector(".highlight button").focus({preventScroll:true});
}

async function historyFor(code) {
  $("next-match").replaceChildren();
  const ticket = state.pending;
  if (!histories.has(code)) $("timeline").hidden = true;
  $("species").textContent = code ? nameFor(code) : "Follow a catch through the years";
  $("latin").textContent = code ? [state.index.taxa[code][1],"DFO code "+code].filter(Boolean).join(" · ") : "";
  for (const b of $("shortcuts").children) b.setAttribute("aria-pressed",String(b.value===code));
  $("insight").textContent = code ? "Loading summer comparisons…" : "Pick a fish or other catch above to see how often it appeared, compare summers and find the largest reported weights.";
  if (!code) return;
  const valid = ()=>ticket===state.pending && code===$("taxon").value;
  try {
    const series = histories.get(code) || await data("history/"+code);
    histories.set(code,series);
    if (valid()) drawHistory(series,code);
  } catch {
    if (!valid()) return;
    $("timeline").hidden = true;
    $("insight").textContent = "The summer comparison could not load. You can still explore the map and tow log. Reload to try again.";
  }
}

function catchTable(tow) {
  const taxa = state.index.taxa;
  const rows = catchOrder(tow.catch, taxa);
  const fragment = document.createDocumentFragment();
  for (const [code, kg, pieces] of rows) {
    const tr = node("tr");
    tr.id="catch-"+code;
    if (String(code)===$("taxon").value) tr.className="highlight";
    const name = node("td");
    name.append(button(taxonName(taxa,code),()=>{
      $("taxon").value = String(code);
      showTows(tow.id,true);
      $("explore").scrollIntoView();
      $("taxon").focus({preventScroll:true});
    },"link"));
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
  scales.select(tow,state.visible);
  shareTow(tow,updateLocation);
  const [cx,cy] = coordinates(tow);
  $("selected-dot").replaceChildren(
    svg("circle",{cx,cy,r:10,fill:"none",stroke:"#ffb66a","stroke-width":2.5}),
    svg("circle",{cx,cy,r:4.2,fill:"#ffbb73",stroke:"#102e39","stroke-width":1.5})
  );
  const hit = entry(tow,$("taxon").value);
  $("focus-catch").textContent = hit ? nameFor(hit[0])+" · "+withUnit(hit[1],"kg")+" · Piece count "+formatNumber(hit[2]) : "";
  $("map-result").textContent = dateLabel(tow.day)+" · "+(hit ? nameFor(hit[0])+" · "+withUnit(hit[1],"kg") : tow.catch.length+" catch entries")+" · Depth "+withUnit(tow.depth,"m");
  document.querySelector(".log-link").hidden = false;
  catchTable(tow);
}

function clearTow() {
  state.selected = null;
  scales.select(null,[]);
  $("map-result").textContent = "";
  document.querySelector(".log-link").hidden = true;
  $("tow").replaceChildren(option("","No matching tows"));
  $("tow").disabled = true;
  $("day").textContent = "No matching tow";
  $("share").hidden = true;
  $("share").removeAttribute("href");
  $("selected-dot").replaceChildren();
  for (const id of ["depth","duration","distance"]) $(id).textContent = "—";
  for (const id of ["focus-catch","coordinates","gear","temperatures","table-id","catch-count"]) $(id).textContent = "";
  $("bars").replaceChildren();
  const row = node("tr"), cell = node("td","No matching tow to display for this selection.");
  cell.colSpan = 3;
  row.append(cell);
  $("rows").replaceChildren(row);
}

function showTows(id, updateLocation) {
  state.visible = filteredTows(state.tows,$("taxon").value);
  const code = $("taxon").value;
  const best = code && largestTow(state.visible,code);
  const max = best && entry(best,code)[1];
  historyFor(code);
  $("dot-label").textContent = code ? "Matching entry" : "Tow start";
  $("map-note").hidden = !state.visible.length;
  $("map-note").textContent = (code ? "Larger dots show heavier reported weights within this summer. Small dots include zero and missing weights. " : "")+"Choose a dot to read its tow log.";
  const dots = document.createDocumentFragment(), picks = [];
  for (const tow of state.visible) {
    const [cx,cy] = coordinates(tow);
    const hit = entry(tow,code);
    const dot = svg("circle",{cx,cy,r:radius(hit?.[1],max),class:"point",fill:"#b4ebdc","fill-opacity":.83,stroke:"#183e4b","stroke-width":0.7});
    const title = svg("title",{});
    title.textContent = tow.id + (hit ? " · "+nameFor(code)+" · "+withUnit(hit[1],"kg") : "");
    dot.append(title);
    dots.append(dot);
    picks.push(option(tow.id,tow.id + " · " + tow.day + (hit ? " · "+withUnit(hit[1],"kg") : "")));
  }
  $("dots").replaceChildren(dots);
  $("tow").replaceChildren(...picks);
  $("count").textContent = state.visible.length + " of " + state.tows.length + " tows";
  $("no-matches").hidden = state.visible.length > 0;
  if (!state.visible.length) {
    clearTow();
    const message = "No " + $("year").value + " tow in this archive has a catch entry for " +
                    taxonName(state.index.taxa,$("taxon").value) + ".";
    $("no-matches-message").textContent = message;
    $("status").textContent = message;
    if (updateLocation) {
      const link = new URL("./",root);
      link.searchParams.set("year",$("year").value);
      link.searchParams.set("taxon",$("taxon").value);
      history.replaceState(null,"",link);
    }
    return;
  }
  $("tow").disabled = false;
  $("status").textContent = "Showing " + state.visible.length + " research tow starts from " + $("year").value + ".";
  selectTow(state.visible.some(t=>t.id===id) ? id : best?.id,updateLocation);
}

async function yearChange(year, id, code = "", updateLocation = true) {
  const ticket = ++state.pending;
  $("tow").disabled = $("taxon").disabled = true;
  $("year").value = year;
  $("explore").setAttribute("aria-busy","true");
  $("weigh-in").inert = $("log").inert = true;
  $("shortcuts").inert = $("best").inert = $("no-matches").inert = true;
  $("status").textContent = "Loading " + year + " survey records…";
  try {
    const rows = await data(year);
    if (state.pending !== ticket) return;
    state.tows = rows;
    state.loadedYear = year;
    $("taxon").value = state.index.observed.includes(String(code)) ? String(code) : "";
    $("tow").disabled = $("taxon").disabled = false;
    showTows(id,updateLocation);
  } catch {
    if (state.pending !== ticket) return;
    if (state.loadedYear) {
      $("year").value = state.loadedYear;
      $("tow").disabled = state.visible.length === 0;
      $("taxon").disabled = false;
      historyFor($("taxon").value);
    }
    $("status").textContent = "This year could not be loaded. Try selecting it again or open a survey tow log below.";
  } finally {
    if (state.pending===ticket) {
      $("explore").removeAttribute("aria-busy");
      $("weigh-in").inert = $("log").inert = false;
      $("shortcuts").inert = $("best").inert = $("no-matches").inert = false;
    }
  }
}

$("year").addEventListener("change",() => yearChange($("year").value, null, $("taxon").value));
$("taxon").addEventListener("change",() => showTows(state.selected?.id,true));
$("show-all").addEventListener("click",() => {
  $("taxon").value = "";
  showTows(null,true);
  $("taxon").focus();
});
$("tow").addEventListener("change",() => selectTow($("tow").value,true));
$("map").addEventListener("click",e => {
  if ($("tow").disabled) return;
  const p = new DOMPoint(e.clientX,e.clientY).matrixTransform($("map").getScreenCTM().inverse());
  let nearest = null, distance = Math.max(16, 11 * 720 / $("map").getBoundingClientRect().width);
  for (const tow of state.visible) {
    const [x,y] = coordinates(tow), d = Math.hypot(p.x-x,p.y-y);
    if (d < distance) { distance = d; nearest = tow; }
  }
  if (nearest) selectTow(nearest.id,true);
});

try {
  state.index = await data("index");
  const years = state.index.years.map(String);
  const sorted = [...state.index.observed].sort((a,b)=>nameFor(a).localeCompare(nameFor(b)));
  $("taxon").replaceChildren(option("","All survey tows"),...sorted.map(c=>option(c,nameFor(c)+" · "+c)));
  for (const [code,label] of [...Object.entries(state.index.shortcuts),["","All tows"]]) {
    const b = button(label,()=>choose(code));
    b.value = code;
    $("shortcuts").append(b);
  }
  $("year").replaceChildren(...[...years].reverse().map(year => option(year,year)));
  const start = state.index.default;
  const firstYear = start.match(/^[A-Z]+(\d{4})/)?.[1] || years[0];
  const year = years.includes(request.get("year")) ? request.get("year") : firstYear;
  $("year").value = year;
  $("year").disabled = false;
  const initial = !request.has("tow") && !request.has("year") && !request.has("taxon");
  await yearChange(year, initial ? start : request.get("tow"), initial ? state.index.defaultCode : request.get("taxon"), false);
} catch {
  $("status").textContent = "The survey index could not be loaded. Reload the page or open a survey tow log below.";
}
