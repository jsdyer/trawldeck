import {compare, locator, options} from './effort-model.mjs';

const $ = id => document.getElementById(id);
const label = document.querySelector('.eyebrow');
const about = document.querySelector('.intro > p');
const source = document.querySelector('.top a[href="#source"]');
const survey = {label:label.textContent, about:about.textContent};
const query = new URLSearchParams(location.search);
const calendar = Array.from({length:12}, (_,i)=>new Date(2020,i,1).toLocaleString('en-CA',{month:'long'}));
const fmt = value => value == null ? '—' : value.toLocaleString('en-CA',{maximumFractionDigits:2});
const gearName = key => key === "fishing" ? "Fishing (unspecified)" : key ? key.replaceAll('_',' ').replace(/^./,letter=>letter.toUpperCase()) : 'All gear types';
const hours = value => value === null ? 'No estimate' : fmt(value)+' h';
const signed = value => (value > 0 ? '+' : '')+fmt(value);
let data, region, comparison, focusMonth;
let surveyAddress = query.get('view')==='effort' ? './' : location.href;
let effortAddress = '?view=effort';

function node(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}

function select(id, items, selected) {
  $(id).replaceChildren(...items.map(([key,text]) => new Option(text,key)));
  if (items.some(([key])=>key===selected)) $(id).value=selected;
}

function place() {
  const box = locator(region.bounds);
  $('effort-map').parentNode.toggleAttribute('hidden',!box);
  if (box) {
    $('effort-map').setAttribute('href','./effort-'+box.side+'.svg');
    Object.entries(box.rect).forEach(([attr,value])=>$('effort-box').setAttribute(attr,value));
  }
  const [w,s,e,n]=region.bounds;
  const lon = v=>Math.abs(v)+'°'+(v<0?'W':'E');
  const lat = v=>Math.abs(v)+'°'+(v<0?'S':'N');
  $('area-name').textContent = region.name;
  $('bounds').textContent=lat(s)+'–'+lat(n)+' · '+lon(w)+'–'+lon(e);
}

function inspect(index) {
  const {number,values} = comparison.months[index];
  const [x,y] = values;
  focusMonth=index;
  const first=$('first-year').value, second=$('second-year').value;
  const gear=$('fleet').value;
  const params = new URLSearchParams({view:'effort',area:region.id,first,second,month:number});
  if (gear) params.set('gear',gear);
  effortAddress='?'+params;
  $('effort-share').href=effortAddress;
  $('effort-link').href=effortAddress;
  if (!$('effort').hidden) history.replaceState(null,'',effortAddress);
  [...$('effort-bars').children].forEach((el,i)=>el.setAttribute('aria-pressed',String(i===index)));
  $('month-name').textContent=calendar[index];
  $('effort-stamp').textContent=calendar[index]+' · '+first+' '+hours(x)+' · '+second+' '+hours(y);
  $('readout').replaceChildren(...values.map((val,i)=>{
    const cell=node('div',i ? second : first);
    cell.append(node('strong',hours(val)));
    return cell;
  }));
  let text;
  if (x===null || y===null) text='A missing estimate cannot be counted as zero. Try a different month, gear type or year.';
  else if (x===y) text='The estimates are equal for these months.';
  else text=fmt(Math.abs(x-y))+' '+(x>y?'more':'fewer')+' hours in '+first+' than in '+second+'.';
  $('contrast').textContent=gearName(gear)+' · '+text;
}

function render(first,second,gear,index) {
  region=data.regions.find(r=>r.id===$('area').value);
  const {years,left,right,gears}=options(region,first,second);
  select('first-year',years.map(y=>[y,y]),left);
  select('second-year',years.filter(y=>y!==left).map(y=>[y,y]),right);
  select('fleet',['',...gears].map(k=>[k,gearName(k)]),gear);
  comparison=compare(region,left,right,$('fleet').value);
  const {months,matched,sums,peak}=comparison;
  $('first-key').textContent=$('first-column').textContent=left;
  $('second-key').textContent=$('second-column').textContent=right;
  $('effort-period').textContent=years.at(-1)+'–'+years[0];

  const max=Math.max(0.04,...months.flatMap(m=>m.values));
  const unit=10**Math.floor(Math.log10(max/4));
  const step=Math.ceil(max/4/unit)*unit;
  $('effort-axis').replaceChildren(...[4,3,2,1,0].map(i=>node('span',fmt(i*step))));
  $('effort-bars').replaceChildren();
  $('effort-table').replaceChildren();
  months.forEach(({values},i)=>{
    const [x,y]=values;
    const button=node('button','');
    const label=calendar[i]+' · '+left+' '+hours(x)+' · '+right+' '+hours(y);
    button.title=label;
    button.setAttribute('aria-label',label);
    button.type='button';
    for (const v of values) {
      const bar=node('b',v===null?'–':'');
      if (v!==null) bar.style.height=(v*25/step)+'%';
      else bar.className='missing';
      button.append(bar);
    }
    button.append(node('span',calendar[i].slice(0,3)));
    button.onclick=()=>inspect(i);
    $('effort-bars').append(button);
    const row=node('tr','');
    row.append(node('th',calendar[i].slice(0,3)),node('td',fmt(x)),node('td',fmt(y)),
      node('td', x===null || y===null ? '—' : signed(x-y)));
    $('effort-table').append(row);
  });
  const result = matched
    ? 'Across '+matched+' shared '+(matched===1?'month':'months')+', '+left+' had '+hours(sums[0])+' and '+right+' had '+hours(sums[1])+'.'
    : 'No months have estimates for both years. Try another gear type or year.';
  $('match').textContent=result+(peak?' The highest estimate in '+left+' was in '+calendar[Number(peak.number)-1]+'.':'');
  place();
  inspect(months[index] ? index : peak ? Number(peak.number)-1 : months.findIndex(m=>m.values[1]!==null));
}

async function load() {
  $('effort-state').textContent='Loading fishing hours…';
  try {
    const r=await fetch(new URL('data/effort.json',import.meta.url));
    if (!r.ok) throw Error('No report');
    data=await r.json();
    select('area',data.regions.map(r=>[r.id,r.name]),query.get('area'));
    render(query.get('first'),query.get('second'),query.get('gear'),Number(query.get('month'))-1);
    const dates=data.regions.flatMap(r=>r.months.map(row=>row.month)).sort();
    const period=m=>calendar[Number(m.slice(5))-1]+' '+m.slice(0,4);
    $('effort-date').textContent='Checked '+data.checked+' · '+period(dates[0])+' to '+period(dates.at(-1))+'. Some areas and gear types have gaps.';
    $('effort-state').hidden=true;
    $('effort-data').hidden=false;
  } catch {
    data=null;
    $('effort-state').textContent='Fishing hours could not be loaded. Try again later, open the original map below or choose Research tows.';
  }
}

function view(show) {
  $('research').hidden=show;
  $('effort').hidden=!show;
  label.textContent=show?'Atlantic & Pacific waters':survey.label;
  about.textContent=show?'Compare fishing seasons off Canada’s coasts. Choose a month to see how many hours vessels appeared to fish, based on their signals.':survey.about;
  source.href=show?'#effort-method':'#source';
  $(show?'effort-link':'survey-link').setAttribute('aria-current','page');
  $(show?'survey-link':'effort-link').removeAttribute('aria-current');
  if (show && !data) load();
}

for (const id of ['area','fleet','first-year','second-year']) {
  $(id).onchange=()=>render($('first-year').value,$('second-year').value,$('fleet').value,
    id==='second-year'?focusMonth:undefined);
}
for (const id of ['survey-link','effort-link']) {
  $(id).addEventListener('click',e=>{
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const show=id==='effort-link';
    if (show && !$('research').hidden) $('survey-link').href=surveyAddress=location.href;
    history.replaceState(null,'',show?effortAddress:surveyAddress);
    view(show);
  });
}
view(query.get('view')==='effort');
