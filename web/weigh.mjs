import {catchPair, dateLabel, formatNumber, measuredCatches, nextSwitch, pairMeasures, switchesLead, weightTies} from "./model.mjs?v=3";

const $=id=>document.getElementById(id);
const key=pair=>pair.map(r=>r[0]).join(".");
const digits=new Intl.NumberFormat("en-CA",{maximumFractionDigits:1});
const unitLabel=(value,unit)=>formatNumber(value)+(unit==="kg" ? " kg" : value===1 ? " piece" : " pieces");

export function comparison({nameFor,onTow,onChange}) {
  const params=new URLSearchParams(location.search);
  const name=nameFor;
  let mode=params.get("measure")==="kg" ? "kg" : "pieces";
  let pair=[],tow=null,next=null,ties=[];
  const pickers=[$("net-a"),$("net-b")];
  const cards=[$("net-left"),$("net-right")];

  function draw() {
    const {values,percent,winner,ratio}=pairMeasures(pair,mode);
    $("by-weight").setAttribute("aria-pressed",String(mode==="kg"));
    $("by-pieces").setAttribute("aria-pressed",String(mode==="pieces"));
    for (const [i, [code]] of pair.entries()) {
      const card=cards[i];
      card.querySelector("span").textContent=name(code);
      card.querySelector("strong").textContent=unitLabel(values[i],mode);
      card.href="#catch-"+code;
      card.dataset.code=code;
      card.setAttribute("aria-label",name(code)+" · "+unitLabel(values[i],mode)+" · inspect catch row "+code);
      pickers[i].value=String(code);
      for (const option of pickers[i].options) option.disabled=option.value===String(pair[1-i][0]);
    }
    $("weigh-in").querySelector(".net-track i").style.width=percent+"%";
    const lead=mode==="kg" ? "the weight" : "the piece count";
    const multiple=ratio<1.05 ? "just over" : "about "+digits.format(ratio)+" times";
    const message=winner===null ? "Both entries have the same "+(mode==="kg"?"weight":"piece count")+"."
      : name(pair[winner][0])+" · "+multiple+" "+lead+" of "+name(pair[1-winner][0])+".";
    $("net-answer").textContent=message;
    const tied=pair[0][1]===pair[1][1] && pair[0][2]!==pair[1][2];
    $("weigh-title").textContent=mode==="pieces" ? "Which catch weighed more?"
      : tied ? "Same weight. Same count?" : switchesLead(pair) ? "Fewer pieces, more weight" : "How do the counts compare?";
    const found=ties.findIndex(p=>p.every(row=>pair.includes(row)));
    $("next-tie").hidden=!ties.length || (found===0 && ties.length===1);
    $("next-tie").textContent=found<0 ? "Find a tie" : "Next tie · "+(found+1)+"/"+ties.length;
    $("try-tie").hidden=tow.id==="NED1993190-37";
    const [mission,set]=tow.id.split("-");
    $("net-evidence").textContent="MISSION "+mission+" · SETNO "+set+". "+
      pair.map(([code,kg,pieces])=>name(code)+" (SPEC "+code+") · "+formatNumber(kg)+" kg · "+unitLabel(pieces,"pieces")).join(". ")+".";
  }

  function chooseMode(value) {
    mode=value;
    $("net-warning").hidden=true;
    draw();
    onChange();
  }
  $("by-weight").onclick=()=>chooseMode("kg");
  $("by-pieces").onclick=()=>chooseMode("pieces");
  $("next-tie").onclick=()=>{
    const found=ties.findIndex(p=>p.every(row=>pair.includes(row)));
    pair=ties[(found+1)%ties.length];
    chooseMode("kg");
  };
  $("next-net").onclick=()=>{if(next) onTow(next.id);};
  for(const picker of pickers) picker.onchange=()=>{
    pair=catchPair(tow,pickers.map(s=>s.value).join("."));
    chooseMode(mode);
  };
  for (const link of [$("back-net"), $("map-net")]) link.addEventListener("click",()=>{
    $(mode==="kg"?"by-weight":"by-pieces").focus({preventScroll:true});
  });
  return {
    select(selected,visible) {
      const requested=selected && selected.id===params.get("tow") ? params.get("pair") : "";
      if(tow!==selected) {
        tow=selected;
        ties=tow ? weightTies(tow) : [];
        pair=tow ? catchPair(tow,requested || "") : [];
        $("net-warning").hidden=!requested || key(pair)===requested;
      }
      $("map-net").hidden=$("weigh-in").hidden=$("back-net").hidden=!pair.length;
      if(!pair.length) return;
      $("net-date").textContent=dateLabel(tow.day)+(tow.duration!=null?" · "+formatNumber(tow.duration)+" min tow":"");
      $("net-key").textContent=tow.id+" · "+(tow.depth==null ? "Depth unreported" : formatNumber(tow.depth)+" m deep");
      const rows=measuredCatches(tow).sort((a,b)=>name(a[0]).localeCompare(name(b[0])));
      for(const picker of pickers) picker.replaceChildren(...rows.map(([code])=>new Option(name(code)+" · "+code,code)));
      $("net-eligible").textContent=rows.length+" of "+tow.catch.length+" entries have positive weights and counts. The full table keeps every entry.";
      $("net-scope").textContent="Two of "+tow.catch.length+" rows. Select a number to inspect."+
        (rows.some(r=>!Number.isInteger(r[2]))?" Survey adjustments can give fractional counts.":"");
      next=nextSwitch(visible,tow.id);
      $("next-net").hidden=!next;
      const other=$("try-net");
      const alternate=tow.id==="TEL2023010-149";
      other.href=alternate ? "?year=2020&tow=NED2020025-67&measure=pieces" : "?year=2023&tow=TEL2023010-149&measure=pieces";
      other.textContent=alternate ? "2020 net" : "2023 net";
      draw();
    },
    append(url) {
      if(!pair.length) return;
      url.searchParams.set("measure",mode);
      url.searchParams.set("pair",key(pair));
    }
  };
}
