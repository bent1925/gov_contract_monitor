(()=>{
"use strict";
const $ = id => document.getElementById(id);
const state = { snapshot:null, mode:"investigate", page:0, size:15 };
const nf = new Intl.NumberFormat("en-US");
const asDate = value => {
  if(!value) return null;
  const d=new Date(value);
  return Number.isNaN(d.getTime()) ? null : d;
};
const fmtDate = value => {
  const date=asDate(value);
  return date ? new Intl.DateTimeFormat("en-US",{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"}).format(date) : "Not specified";
};
const daysLeft = value => {
  const date=asDate(value);
  return date ? Math.ceil((date.getTime()-Date.now())/86400000) : null;
};
function make(tag, css, content){
  const el=document.createElement(tag);
  if(css) el.className=css;
  if(content !== undefined) el.textContent=content;
  return el;
}
function updateTabs(mode){
  state.mode=mode;state.page=0;
  $("tab-leads").setAttribute("aria-pressed",String(mode==="investigate"));
  $("tab-all").setAttribute("aria-pressed",String(mode==="all"));
  render();
}
function describeSetAside(r){
  return r.set_aside_description || r.set_aside || "Not specified";
}
function formatLocation(r){
  return [r.state,r.country].filter(Boolean).join(", ") || "Not specified";
}
function optionList(el, values){
  for(const value of [...new Set(values)].sort((a,b)=>a.localeCompare(b))){
    const opt=make("option","",value);opt.value=value;el.append(opt);
  }
}
function noticeRow(r){
  const row=make("article","row");
  const overview=make("div");
  const title=make(/^[a-f0-9]{32}$/i.test(r.id)?"a":"span","row-title",r.title||"Untitled notice");
  if(title.tagName==="A"){
    title.href="https://sam.gov/opp/"+r.id+"/view";
    title.target="_blank";title.rel="noopener noreferrer";
  }
  overview.append(title, make("div","row-sub",r.agency||"Agency not specified"),
    make("div","row-sub",[
      r.solicitation?"Solicitation "+r.solicitation:"",
      r.naics?"NAICS "+r.naics:"",
      r.psc?"PSC "+r.psc:""
    ].filter(Boolean).join(" · ")));
  const date=make("div","row-date");
  const days=daysLeft(r.deadline);
  date.append(make("span","row-caption","RESPONSE DUE"),make("span","",fmtDate(r.deadline)));
  date.append(make("div","row-sub",days===null?"Verify deadline":days<=0?"Check current notice":days+" day"+(days===1?"":"s")+" left"));
  const geo=make("div");
  geo.append(make("span","row-caption","LOCATION / SET-ASIDE"),make("div","",formatLocation(r)),make("div","row-sub",describeSetAside(r)));
  const fit=make("div");
  fit.append(make("span","row-status "+(r.fit==="investigate"?"lead":""),r.fit==="investigate"?"Investigate":"Outside profile"),
    make("div","row-sub",r.priority+" / 100 priority pts"));
  const details=make("details","row-details");
  details.append(make("summary","","Screening details"));
  const dc=make("div","details-content");
  for(const item of [
    ["Why it surfaced",r.reasons],["Exclusions / limits",[...(r.blockers||[]),...(r.unknowns||[])]]
  ]){
    const box=make("div");box.append(make("h4","",item[0]));
    const ul=make("ul");
    const entries=(item[1]||[]).length?item[1]:["No positive indicator recorded."];
    entries.forEach(v=>ul.append(make("li","",v)));
    box.append(ul);dc.append(box);
  }
  details.append(dc);
  row.append(overview,date,geo,fit,details);
  return row;
}
function empty(title,message){
  const el=make("div","empty");el.append(make("h3","",title),make("p","",message));
  $("results").replaceChildren(el);$("pager").hidden=true;
}
function render(){
  const s=state.snapshot;
  if(!s)return;
  if(s.status!=="live"){
    $("result-count").textContent="Awaiting first live snapshot";
    empty("The monitor is ready","The next successful GitHub Actions refresh will populate this dashboard with real public notices. No synthetic listings are shown.");
    return;
  }
  const search=$("query").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const geo=$("state").value,aside=$("aside").value,sort=$("sort").value;
  // Drop records whose recorded deadline has passed since snapshot creation.
  const current=s.records.filter(r=>!asDate(r.deadline)||asDate(r.deadline)>new Date());
  const matches=current.filter(r=>
    (state.mode==="all"||r.fit==="investigate")&&
    (!geo||formatLocation(r)===geo)&&(!aside||describeSetAside(r)===aside)&&
    search.every(term=>[r.title,r.agency,r.naics,r.psc,r.solicitation,r.set_aside,r.set_aside_description,r.state,r.country].join(" ").toLowerCase().includes(term)));
  const val=(r,k,missing)=>asDate(r[k])?.getTime()??missing;
  matches.sort((a,b)=>{
    if(sort==="deadline") return val(a,"deadline",Infinity)-val(b,"deadline",Infinity)||a.title.localeCompare(b.title);
    if(sort==="posted") return val(b,"posted",0)-val(a,"posted",0)||a.title.localeCompare(b.title);
    if(sort==="title") return a.title.localeCompare(b.title);
    return (a.fit==="investigate"?0:1)-(b.fit==="investigate"?0:1)||b.priority-a.priority||val(a,"deadline",Infinity)-val(b,"deadline",Infinity)||a.title.localeCompare(b.title);
  });
  state.page=Math.max(0,Math.min(state.page,Math.ceil(matches.length/state.size)-1));
  $("result-count").textContent=nf.format(matches.length)+" matching notice"+(matches.length===1?"":"s")+" · "+nf.format(current.length)+" not known expired";
  if(!matches.length){
    empty("No matching opportunities",state.mode==="investigate"?"Try All solicitations to inspect notices outside the illustrative supplier profile.":"Try a different search or clear the filters.");
    return;
  }
  const start=state.page*state.size,end=Math.min(start+state.size,matches.length);
  $("results").replaceChildren(...matches.slice(start,end).map(noticeRow));
  $("pager").hidden=matches.length<=state.size;
  $("page-label").textContent=nf.format(start+1)+"–"+nf.format(end)+" of "+nf.format(matches.length);
  $("prev").disabled=state.page===0;$("next").disabled=end===matches.length;
}
// The public GitHub snapshot can refresh independently of a Render deployment.
async function fetchSnapshot(url){
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),5000);
  try{
    const response=await fetch(url,{cache:"no-store",signal:controller.signal});
    if(!response.ok)throw new Error("fetch failed");
    const s=await response.json();
    if(s.schema_version!==1||!Array.isArray(s.records)||!["waiting","live"].includes(s.status))throw new Error("invalid snapshot");
    return s;
  }finally{clearTimeout(timer);}
}
async function load(){
  try{
    const results=await Promise.allSettled([
      fetchSnapshot("https://raw.githubusercontent.com/bent1925/gov_contract_monitor/main/public/data/latest.json"),
      fetchSnapshot("./data/latest.json")
    ]);
    const snapshots=results.filter(r=>r.status==="fulfilled").map(r=>r.value);
    if(!snapshots.length)throw new Error("no snapshot available");
    const rank=s=>s.status==="live"?(asDate(s.generated_at)?.getTime()??0):-1;
    const s=snapshots.sort((a,b)=>rank(b)-rank(a))[0];
    state.snapshot=s;
    // The download must match the actual snapshot selected above.
    $('download').href=URL.createObjectURL(new Blob([JSON.stringify(s,null,2)],{type:"application/json"}));
    $('download').download="sam-gov-latest.json";
    if(s.status==="live"){
      const asOf=asDate(s.generated_at);
      const stale=!asOf||Date.now()-asOf.getTime()>2*86400000;
      $("live-dot").classList.add(stale?"stale":"live");
      $("snapshot-status").textContent=stale?"Snapshot may be stale":"Latest published snapshot";
      $("snapshot-date").textContent="Updated "+fmtDate(s.generated_at)+" (UTC)";
      $("snapshot-window").textContent="Posted "+fmtDate(s.posted_from)+" – "+fmtDate(s.posted_to);
      $("stat-fetched").textContent=nf.format(s.fetched);
      $("stat-open").textContent=nf.format(s.displayed);
      $("stat-leads").textContent=nf.format(s.investigate);
      optionList($("state"),s.records.map(formatLocation));
      optionList($("aside"),s.records.map(describeSetAside));
      // An empty lead set is itself informative; show the entire available inventory
      // rather than greeting first-time visitors with an empty list.
      if(!s.records.some(r=>r.fit==="investigate"&&(!asDate(r.deadline)||asDate(r.deadline)>new Date()))){
        state.mode="all";
        $("tab-leads").setAttribute("aria-pressed","false");
        $("tab-all").setAttribute("aria-pressed","true");
      }
    }else{
      $("snapshot-status").textContent="Awaiting first refresh";
      $("snapshot-date").textContent="No live data published yet";
      $("snapshot-window").textContent="Daily refresh configured";
      $("download").hidden=true;
    }
    render();
  }catch(err){
    $("snapshot-status").textContent="Snapshot unavailable";
    $("snapshot-date").textContent="Unable to load data";
    $("download").hidden=true;
    $("result-count").textContent="Unable to load data";
    empty("Data is temporarily unavailable","Check the latest GitHub Actions refresh or try again later.");
  }
}
$("tab-leads").addEventListener("click",()=>updateTabs("investigate"));
$("tab-all").addEventListener("click",()=>updateTabs("all"));
for(const id of ["query","state","aside","sort"]){$(id).addEventListener(id==="query"?"input":"change",()=>{state.page=0;render()})}
$("clear").addEventListener("click",()=>{for(const id of ["query","state","aside"])$(id).value="";$("sort").value="priority";state.page=0;render()});
$("prev").addEventListener("click",()=>{state.page--;render();$("result-count").scrollIntoView({block:"nearest",behavior:"smooth"})});
$("next").addEventListener("click",()=>{state.page++;render();$("result-count").scrollIntoView({block:"nearest",behavior:"smooth"})});
load();

})();
