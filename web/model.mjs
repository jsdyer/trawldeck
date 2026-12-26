const decimal = new Intl.NumberFormat("en-CA", {maximumFractionDigits: 3});
const precise = new Intl.NumberFormat("en-CA", {maximumSignificantDigits: 3});

export function formatNumber(value) {
  if (value == null) return "Not recorded";
  return value !== 0 && Math.abs(value) < 0.001 ? precise.format(value) : decimal.format(value);
}

export function withUnit(value, unit) {
  return value == null ? "Not recorded" : formatNumber(value) + " " + unit;
}

export function taxonName(index, code) {
  const [common, scientific] = index[String(code)] || [];
  return common || scientific || "DFO taxon " + code;
}

export function catchOrder(catchRows, taxa) {
  return [...catchRows].sort((a,b) =>
    (b[1] ?? -1) - (a[1] ?? -1) || taxonName(taxa,a[0]).localeCompare(taxonName(taxa,b[0])));
}

export function filteredTows(tows, code) {
  if (!code) return tows;
  return tows.filter(tow => tow.catch.some(([id]) => String(id) === code));
}

export function coordinates(tow) {
  return [((tow.lon + 69) / 12.4) * 720, ((47.7 - tow.lat) / 6.05) * 500];
}

export function dateLabel(day) {
  return new Intl.DateTimeFormat("en-CA", {year:"numeric", month:"long", day:"numeric", timeZone:"UTC"}).format(new Date(day + "T12:00:00Z"));
}

// Each DFO code appears at most once in a tow. Keep zero and missing distinct.
export function entry(tow, code) {
  return tow.catch.find(row => String(row[0]) === String(code));
}

export function share(row) {
  return row.total ? 100 * (row.positive || 0) / row.total : null;
}

export function largestTow(tows, code) {
  let best = null, max = 0;
  for (const tow of tows) {
    const weight = entry(tow, code)?.[1];
    if (weight > max) { max = weight; best = tow; }
  }
  return best;
}

export function radius(kg, max) {
  return kg > 0 && max > 0 ? Math.max(3.6, 15 * Math.sqrt(kg / max)) : 3.6;
}

// Compare only rows that can be read in both units. Keep every row in the log.
export function measuredCatches(tow) {
  return tow.catch.filter(r=>r[1]>0 && r[2]>0);
}

export function catchPair(tow, requested = "") {
  const rows = measuredCatches(tow);
  if (rows.length<2) return [];
  if (/^\d+\.\d+$/.test(requested)) {
    const [a,b] = requested.split(".").map(code=>rows.find(r=>String(r[0])===code));
    if (a && b && a!==b) return [a,b];
  }
  const first = rows.sort((a,b)=>b[2]-a[2] || a[0]-b[0])[0];
  const second = rows.filter(r=>r!==first).sort((a,b)=>b[1]-a[1] || a[0]-b[0])[0];
  return [first,second];
}

export function switchesLead([a,b]) {
  return Boolean(a && b && (a[1]-b[1])*(a[2]-b[2])<0);
}

export function nextSwitch(tows, id) {
  const i = tows.findIndex(t=>t.id===id);
  for (let n=1;n<tows.length;n++) {
    const tow = tows[(i+n)%tows.length];
    if (switchesLead(catchPair(tow))) return tow;
  }
  return null;
}

export function pairMeasures(pair, unit) {
  const key=unit==="kg" ? 1 : 2;
  const values=pair.map(r=>r[key]);
  const [a,b]=values;
  return {values, percent:100*a/(a+b), winner:a===b ? null : Number(b>a),
          ratio:Math.max(a,b)/Math.min(a,b)};
}

// The equality test uses the published values before display rounding.
// A group of three tied codes contributes all three possible pairs.
export function weightTies(tow) {
  const rows=measuredCatches(tow).sort((a,b)=>b[1]-a[1] || b[2]-a[2] || a[0]-b[0]);
  const pairs=[];
  for(let i=0;i<rows.length;i++) {
    for(let j=i+1;j<rows.length && rows[j][1]===rows[i][1];j++) {
      if(rows[i][2]!==rows[j][2]) pairs.push([rows[i],rows[j]]);
    }
  }
  return pairs;
}
