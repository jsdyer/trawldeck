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
