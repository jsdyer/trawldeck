// Hours summed over all vessel tracks in a study box. No row means no estimate.
export function options(region, left, right) {
  const years = [...new Set(region.months.map(row => row.month.slice(0, 4)))].sort().reverse();
  if (!years.includes(left)) left = years[0];
  if (!years.includes(right) || right === left) right = years.find(y => y !== left);
  const gear = new Set();
  for (const row of region.months) {
    if ([left, right].includes(row.month.slice(0, 4))) Object.keys(row.gear).forEach(k => gear.add(k));
  }
  return {years, left, right, gears: [...gear].sort()};
}

export function compare(region, left, right, gear = '') {
  const calendar = new Map(region.months.map(row => [row.month, row]));
  const months = Array.from({length:12}, (_,i) => {
    const number = String(i+1).padStart(2,'0');
    const values = [left,right].map(y => {
      const record = calendar.get(y+'-'+number);
      return (gear ? record?.gear[gear] : record?.hours) ?? null;
    });
    return {number, values};
  });
  const matched = months.filter(m => m.values.every(Number.isFinite));
  const sums = [0,1].map(i => matched.reduce((sum,m)=>sum + m.values[i], 0));
  const peak = months.filter(m => m.values[0] !== null).sort((a,b)=> b.values[0]-a.values[0])[0];
  return {months, matched:matched.length, sums, peak};
}

export function locator([w,s,e,n]) {
  for (const [side,west,east,south,north] of [['west',-138,-117,46,55],['east',-71,-46,40,51]]) {
    if (w < west || e > east || s < south || n > north) continue;
    const dx = 352/(east-west), dy = 232/(north-south);
    return {side, rect:{x:(w-west)*dx,y:(north-n)*dy,width:(e-w)*dx,height:(n-s)*dy}};
  }
  return null;
}
