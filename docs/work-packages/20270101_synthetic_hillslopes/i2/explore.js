"use strict";
const $ = id => document.getElementById(id);
const records = JSON.parse($("records").textContent);
const selected = id => $(id).selectedOptions[0].text;
const list = (size, name) => Array.from({length:size},(_,i)=>[i,name(i)]);
const clock = x => String(x).padStart(2,"0")+":00";
const hours = h => clock(h)+"–"+clock(h+1);
const time = t => (7+Math.floor(t/24))+" Jan "+hours(t%24);
const reach = i => 50*i+"–"+50*(i+1)+" m";
const fmt = v => v==null?"Unavailable":typeof v!=="number"?v:v===0?"0":
  v<.001?v.toExponential(2):v.toLocaleString("en-US",{maximumFractionDigits:3});
function choices(id,pairs,value){
  $(id).replaceChildren(...pairs.map(([key,name])=>new Option(name,key,key===value,key===value)));
}
const storms=[["C1","Dry start · 60 mm in 12 h"],["C2","Dry start · 60 mm in 1 h"],
  ["C3","Wet start · 60 mm in 12 h"],["C4","Wet start · 60 mm in 1 h"],["C5","Wet start · no new rain"]];
for(const id of ["rainA","rainB"])choices(id,storms,"C3");
choices("day",list(7,i=>7+i),0);
choices("hour",list(24,hours),16);
choices("section",list(6,reach),4);
function soils(reset=false){
  const width=$("width").value;
  const opts=[["FFF","Uniform · 600 mm"],["shallow","Shallower · 900, 600, 300 mm"],["deep","Deeper · 300, 600, 900 mm"]];
  if(width==="equal"){
    opts.push(["single","One column · 600 mm"]);
    if($("grade").value==="straight")opts.push(["free-uniform","Free bottom · 600 mm"],["free-shallow","Free bottom · 900, 600, 300 mm"]);
  }else{
    const d=width==="inward"?680:520;
    opts.push(["shallow-mean","Uniform "+d+" mm · matches shallower"],["deep-mean","Uniform "+(1200-d)+" mm · matches deeper"]);
  }
  for(const id of ["left","right"]){
    const current=$(id).value;
    const keep=!reset && opts.some(([k])=>k===current);
    choices(id,opts,keep?current:id==="left"?"FFF":"shallow");
  }
}
function download(name,rows){
  const csv=rows.map(row=>row.map(value=>'"'+String(value??"Unavailable").replaceAll('"','""')+'"').join(",")).join("\r\n");
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  a.download=name+".csv";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
$("worked").hidden=false;
$("worked").onclick=()=>{
  const rows=[["Table","Row","Measure","Value"]];
  for(const table of document.querySelectorAll("article table")){
    for(const r of table.tBodies[0].rows){
      for(let j=1;j<r.cells.length;j++)rows.push([table.caption.textContent,r.cells[0].textContent,
        table.rows[0].cells[j].textContent,r.cells[j].textContent.replaceAll(",","")]);
    }
  }
  download("forest-soil-example",rows);
};
function key(soil,storm){
  const w=$("width").value;
  const profile=soil==="single"?"single-F":soil.startsWith("free-")?soil:w+"-"+soil;
  return $("grade").value+"-"+profile+"-"+storm;
}
async function unpack(record){
  if(typeof record.hours==="string"){
    const bytes=Uint8Array.from(atob(record.hours),c=>c.charCodeAt(0));
    const body=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
    record.hours=await new Response(body).json();
  }
  return record;
}
const quantities=["Space at start (m³)","Space at end (m³)","Rain at ground (m³)","Infiltration (m³)",
  "Direct runoff out (m³)","Local soil return (m³)","Surface water in (m³)","Lateral water in (m³)",
  "Lateral water out (m³)","Of surface inflow, earlier return (m³)"];
const out = a => a[4]+a[5];
function exportPair(pair,names){
  const headers=["Case","Gradient","Width","Soil","Weather","Day in January","Hour starting","Start (m)","End (m)","Width (m)","Soil depth (mm)","Capacity (m³)",...quantities,"Outlet water (m³)"];
  const rows=[headers];
  pair.forEach(({shape,hours},k)=>{
    const prefix=[k+1,selected("grade"),selected("width"),...names[k]];
    hours.forEach((sections,t)=>sections.forEach((a,i)=>{
      const length=300/sections.length;
      rows.push([...prefix,7+Math.floor(t/24),t%24,i*length,(i+1)*length,...shape[i],...a,i===sections.length-1?out(a):""]);
    }));
  });
  download("forest-soil-hours",rows);
}
function table(title,heads,rows,pick=-1){
  const head=["Measure",...heads].map(h=>'<th scope="col">'+h+'</th>').join("");
  const body=rows.map(([name,values],i)=>'<tr'+(i===pick?' class="pick"':'')+'><th scope="row">'+name+'</th>'+
    values.map(v=>'<td>'+fmt(v)+'</td>').join("")+'</tr>').join("");
  return '<div class="scroller" role="region" aria-label="'+title+'" tabindex="0"><table><caption>'+title+
    '</caption><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>';
}
function plot(title,values){
  const high=Math.max(...values.flat().filter(v=>v!=null))||1;
  const step=10**Math.floor(Math.log10(high));
  const max=step*Math.ceil(high/step);
  let svg='<svg viewBox="0 0 414 225" role="img" aria-label="'+title+'"><text x="72" y="18">Volume (m³)</text>';
  for(const v of [0,max/2,max]){
    const y=172-136*v/max;
    svg+='<path stroke="#bcced0" d="M72 '+y+'H403"/><text x="66" y="'+(y+5)+'" text-anchor="end">'+Number(v.toPrecision(3))+'</text>';
  }
  for(let i=0;i<6;i++){
    const x=75+i*54;
    for(let k=0;k<2;k++){
      const v=values[k][i];
      const pos=x+4+k*22;
      if(v==null)continue;
      const h=136*v/max;
      svg+='<rect x="'+pos+'" y="'+(172-h)+'" width="19" height="'+h+'" fill="'+(k?"#006755":"#ab4606")+'"/>';
      svg+='<text x="'+(pos+9)+'" y="189" text-anchor="middle">'+(k+1)+'</text>';
    }
    svg+='<text x="'+(x+25)+'" y="206" text-anchor="middle">'+((i+1)*50)+'</text>';
  }
  return '<figure><figcaption>'+title+'</figcaption>'+svg+'<text x="229" y="222" text-anchor="middle">Section end from divide (m) → outlet</text></svg></figure>';
}

let sequence=0;
async function update(){
  const iteration=++sequence;
  const t=Number($("day").value)*24+Number($("hour").value);
  const i=Number($("section").value);
  const ids=[["left","rainA"],["right","rainB"]];
  const names=ids.map(row=>row.map(selected));
  const heads=names.map(([soil,rain],k)=>(k+1)+" · "+soil+"<br>"+rain);
  $("prev").setAttribute("aria-disabled",t===0);
  $("next").setAttribute("aria-disabled",t===167);
  $("save").disabled=true;
  const pair=await Promise.all(ids.map(([a,b])=>unpack(records[key($(a).value,$(b).value)])));
  if(iteration!==sequence)return;
  const both=fn=>pair.map((r,k)=>fn(r.total,r.hours[t],r.shape,k));
  const first=both((s,a,shape)=>s.first_return_hour==null?"None":time(s.first_return_hour)+", "+(shape.length===1?"0–300 m":reach(s.first_section-1)));
  const local=both((s,a)=>a.length===1?null:a[i]);
  const summary=both((s,a,shape,k)=> (k+1)+". "+names[k].join(", ")+". "+
    (local[k]?"Local return "+fmt(local[k][5])+" m³. ":"No separate section. ")+
    "Outlet "+fmt(out(a.at(-1)))+" m³ this hour, "+fmt(s.outlet_m3)+" m³ this week.");
  $("answer").textContent=selected("grade")+", "+selected("width")+". "+time(t)+", "+reach(i)+". "+summary.join(" ");
  const fields=[
    ["Pore capacity (m³)","capacity_m3"],["Soil water at 06:00 (m³)","opening_m3"],["Space at 06:00 (m³)","room_m3"],
    ["Return upstream (m³)","internal_return_m3"],["Return at outlet (m³)","toe_return_m3"],["All return (m³)","return_m3"],
    ["Direct runoff at outlet (m³)","toe_direct_m3"],["Surface outflow (m³)","outlet_m3"],["Underground outflow at foot (m³)","lateral_out_m3"],
    ["Bottom drainage (m³)","bottom_m3"],["Sediment at outlet (kg)","outlet_kg"]
  ];
  let html=table("Whole hillside · 7–13 January, opening values on 7 January",heads,[
    ...fields.map(([label,key])=>[label,both(s=>s[key])]),
    ["First return",first],["First surface outflow",both((s,a,shape,k)=>{
      const start=pair[k].hours.findIndex(r=>out(r.at(-1))>0);
      return start<0?"None":time(start);
    })],["Highest hourly volume (m³)",both(s=>s.peak_m3)],["Peak hour",both(s=>s.peak_hour==null?"None":time(s.peak_hour))]
  ]);
  $("summary").innerHTML=html;
  $("detail").textContent=time(t)+" · "+reach(i);
  html=table("Outlet at 300 m · "+time(t),heads,[
    ["Direct runoff (m³)",both((s,a)=>a.at(-1)[4])],["Local return (m³)",both((s,a)=>a.at(-1)[5])],
    ["Surface outflow (m³)",both((s,a)=>out(a.at(-1)))],["Mean discharge (L/s)",both((s,a)=>out(a.at(-1))/3.6)]
  ]);
  const plotTitle="Local soil return by section (m³) · "+time(t);
  const values=both((s,a)=>a.length===1?Array(6).fill(null):a.map(row=>row[5]));
  if(local.some(a=>a)){
    html+='<p><b class="a">1 · '+names[0].join(", ")+'</b><br><b class="b">2 · '+names[1].join(", ")+'</b></p>';
    const none=values.every(series=>series.every(v=>!v));
    html+='<p>'+(none?"Neither calculation reports positive return for a separate 50 m section in this hour.":values.map((row,k)=>{
      const j=row.findIndex(v=>v>0);
      return "Case "+(k+1)+(j<0?row[0]==null?" has one column.":" has no return.":" first shows return downhill at "+reach(j)+".");
    }).join(" "))+'</p>';
    html+='<div class="pair">'+plot(plotTitle,values)+table(plotTitle,heads,list(6,reach).map(([j,s])=>[s+(i===j?" · selected":""),values.map(a=>a[j])]),i)+'</div>';
  }
  if(local.some(a=>!a))html+='<p>Unavailable means that one column covers the entire hill. The calculation cannot resolve this 50 m section.</p>';
  html+=table("Water at "+reach(i)+" · "+time(t),heads,[
    ["Width (m)",both((s,a,w)=>w.length===1?null:w[i][0])],["Depth (mm)",both((s,a,w)=>w.length===1?null:w[i][1])],
    ["Capacity (m³)",both((s,a,w)=>w.length===1?null:w[i][2])],...quantities.map((name,j)=>[name,local.map(a=>a?.[j])])
  ]);
  $("local").innerHTML=html;
  $("save").onclick=()=>exportPair(pair,names);
  $("save").disabled=false;
}
function refresh(){
  update().catch(()=>{$("answer").textContent="Could not load the hourly records. The worked example and tables above remain available.";});
}
function changeHour(step){
  const t=Number($("day").value)*24+Number($("hour").value)+step;
  if(t<0||t>=168)return;
  $("day").value=Math.floor(t/24);
  $("hour").value=t%24;
  refresh();
}
$("prev").onclick=()=>changeHour(-1);
$("next").onclick=()=>changeHour(1);
$("omit").onclick=()=>{
  $("grade").value="straight";
  $("width").value="inward";
  soils(true);
  $("left").value="shallow";
  $("rainA").value="C3";
  $("rainB").value="C5";
  refresh();
};
$("inputs").onchange=e=>{
  if(["grade","width"].includes(e.target.id))soils();
  refresh();
};
$("inputs").onreset=()=>setTimeout(()=>{soils(true);refresh();},0);
if("DecompressionStream" in window){
  soils(true);
  $("loading").hidden=true;
  $("tool").hidden=false;
  update().then(()=>$("answer").setAttribute("role","status"));
}
