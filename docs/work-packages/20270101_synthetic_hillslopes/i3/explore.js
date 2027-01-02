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
  download("cover-example",rows);
};
async function unpack(record){
  if(typeof record.payload==="string"){
    const bytes=Uint8Array.from(atob(record.payload),c=>c.charCodeAt(0));
    const body=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
    record.payload=await new Response(body).json();
  }
  return record;
}
function table(title,heads,rows,pick=-1){
  const head=["Measure",...heads].map(h=>'<th scope="col">'+h+'</th>').join("");
  const body=rows.map(([name,values],i)=>'<tr'+(i===pick?' class="pick"':'')+'><th scope="row">'+name+'</th>'+
    values.map(v=>'<td>'+fmt(v)+'</td>').join("")+'</tr>').join("");
  return '<div class="scroller" role="region" aria-label="'+title+'" tabindex="0"><table><caption>'+title+
    '</caption><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>';
}
const covers=[["RBB","Rock → burn → burn"],["RBF","Rock → burn → forest"],["RFF","Rock → forest → forest"],
  ["FBR","Forest → burn → rock"],["FFF","All forest"],["BBB","All burn"]];
const controls={
  receiver:[["receiver-narrow","Narrowing below rock"],["receiver-wide","Widening below rock"]],
  "forest-rock":[["forest-rock-head","Forest · rock uphill"],["forest-rock-spread","Forest · rock throughout"]]
};
choices("day",list(7,i=>7+i),0);
choices("hour",list(24,hours),6);
choices("section",list(6,reach),4);
const interval=(x,len)=>x+"–"+(x+len)+" m";
function stations(reset=false){
  choices("station",list(100,i=>interval(50*$("section").value+i/2,.5)),reset?0:+$("station").value);
}
function landscapes(reset=false){
  const area=controls[$("width").value];
  $("grade").disabled=!!area;
  if(area)$("grade").value="straight";
  const opts=area||covers;
  ["left","right"].forEach((id,index)=>{
    const old=$(id).value;
    choices(id,opts,!reset && opts.some(([v])=>v===old)?old:opts[index][0]);
  });
}
function key(id){
  const w=$("width").value;
  return (controls[w]?"":$("grade").value+"-"+w+"-")+$(id).value+"-"+$("storm").value;
}
function crossing(r,h,i){
  const a=r.payload[0];
  return i===5?a[h*6+i][2]+a[h*6+i][3]:a[h*6+i+1][4];
}
function profile(r,t,len){
  const [,weekly,detail]=r.payload;
  const bins=[];
  weekly.forEach((points,i)=>{
    const load=detail[t*6+i],width=r.sections[i].width_m;
    for(let j=0;j<100;j+=len*2){
      const a=[0,0,0,0];
      for(let p=j;p<j+len*2;p++){
        const delta=load?load[p+1]-load[p]:0;
        a[0]+=Math.max(delta,0);
        a[1]+=Math.max(-delta,0);
        a[2]+=points[p][0];
        a[3]+=points[p][1];
      }
      bins.push({x:i*50+j/2,width,a});
    }
  });
  return bins;
}
function plot(series,j,names,stamp){
  const title=["Pickup","Deposition"][j]+" · "+stamp+" (kg/m)";
  const v=series.map(s=>s.map(b=>b.a[j]/10));
  const high=Math.max(...v.flat());
  const max=high||1;
  let svg='<svg viewBox="0 0 440 265" role="img" aria-label="'+title+'"><text x="79" y="20">kg/m</text>';
  for(const f of [0,.5,1]){
    const y=207-f*170;
    svg+='<path stroke="#bcced0" d="M78 '+y+'H414"/><text x="72" y="'+(y+5)+'" text-anchor="end">'+Number((f*max).toPrecision(3))+'</text>';
  }
  for(let i=0;i<=3;i++){
    const x=78+i*112;
    svg+='<path stroke="#849da1" d="M'+x+' 29V207"/><text x="'+x+'" y="227" text-anchor="middle">'+i*100+'</text>';
  }
  svg+='<text x="238" y="251" text-anchor="middle">Distance from divide (m) → outlet</text>';
  const peaks=v.map((a,k)=>{
    const peak=Math.max(...a);
    const path=a.map((n,i)=>"M"+(78+i*11.2)+" "+(207-n/max*170)+"h11.2").join("");
    svg+='<path stroke-width="3" fill="none" '+(k?'stroke="#006755" stroke-dasharray="5 3"':'stroke="#ab4606"')+' d="'+path+'"/>';
    return (k?"Second":"First")+(peak?" peaks at "+fmt(peak)+" kg/m over "+interval(10*a.indexOf(peak),10):" has zero throughout")+".";
  });
  const rows=v[0].map((x,i)=>[interval(10*i,10),[x,v[1][i]]]);
  return '<div><figure><figcaption>'+title+'</figcaption>'+svg+'</svg></figure><p>'+peaks.join(" ")+'</p><details><summary>Read values for ‘'+title+'’</summary>'+
    table(title,names,rows)+'</details></div>';
}
const labels=["Ground rain (m³)","Infiltration (m³)","Direct runoff (m³)","Local soil return (m³)","Surface in (m³)",
  "Through soil in (m³)","Through soil out (m³)","Sediment in (kg)","Pickup (kg)","Deposition (kg)","Sediment out (kg)",
  "Rill depth at end (mm)","Soil stress at end (Pa)","Critical stress (Pa)","Capacity at end (kg)","Earlier return in surface inflow (m³)"];
const grade=(i,g)=>g==="straight"?30:g==="convex"?10+40*(i+1)/6:50-40*(i+1)/6;
function exportsFor(pair,names,t){
  const base=["Case","Landscape","Gradient","Width test","Weather","January 1980 day","Hour starting","Start (m)","End (m)","Width (m)"];
  const prefix=pair.map((r,k)=>[r.total.case,names[k],selected("grade"),selected("width"),selected("storm")]);
  $("save").onclick=()=>{
    const rows=[[...base,"End gradient (%)",...labels,"Crossing (m³)","Mean (L/s)","Mean per width (L/s/m)"]];
    pair.forEach((r,k)=>r.payload[0].forEach((a,n)=>{
      const h=Math.floor(n/6),i=n%6,w=r.sections[i].width_m,q=crossing(r,h,i);
      rows.push([...prefix[k],7+Math.floor(h/24),h%24,i*50,i*50+50,w,grade(i,$("grade").value),...a,q,q/3.6,q/3.6/w]);
    }));
    download("cover-hours",rows);
  };
  $("points").onclick=()=>{
    const measures=["Hour pickup","Hour deposition","Week pickup","Week deposition"];
    const rows=[[...base,...measures.flatMap(m=>["kg","kg/m","kg/m²"].map(u=>m+" ("+u+")"))]];
    pair.forEach((r,k)=>{
      for(const len of [.5,10]){
        for(const {x,width,a} of profile(r,t,len)){
          rows.push([...prefix[k],7+Math.floor(t/24),t%24,x,x+len,width,...a.flatMap(v=>[v,v/len,v/len/width])]);
        }
      }
    });
    download("cover-distance",rows);
  };
}
let version=0;
async function show(){
  const seq=++version;
  $("points").disabled=$("save").disabled=true;
  const pair=await Promise.all(["left","right"].map(id=>unpack(records[key(id)])));
  if(seq!==version)return;
  const t=24*$("day").value+(+$("hour").value),i=+$("section").value,j=+$("station").value;
  const names=["First · "+selected("left"),"Second · "+selected("right")];
  const stamp=time(t);
  const totals=pair.map(r=>r.total);
  const cases=pair.map(r=>r.payload[0][t*6+i]);
  const widths=pair.map(r=>r.sections[i].width_m);
  const q=pair.map(r=>crossing(r,t,i));
  $("prev").setAttribute("aria-disabled",String(t===0));
  $("next").setAttribute("aria-disabled",String(t===167));
  $("answer").textContent=[selected("storm"),selected("grade"),selected("width"),stamp,selected("station")].join(" · ")+". "+
    names.map((n,k)=>n+" delivered "+fmt(totals[k].outlet_kg)+" kg this week and "+fmt(pair[k].payload[0][6*t+5][10])+" kg this hour.").join(" ");
  const measures=[["Surface to middle (m³)","to_middle_m3"],["Surface to lower strip (m³)","to_lower_m3"],["Surface out (m³)","outlet_m3"],
    ["Through soil out (m³)","lateral_toe_m3"],["Peak hourly mean (L/s)","peak_l_s"],["Peak hour","peak_hour"],["Hill pickup (kg)","gain_kg"],
    ["Hill deposition (kg)","loss_kg"],["Sediment to lower strip (kg)","to_lower_kg"],["Lower pickup (kg)","lower_pickup_kg"],
    ["Lower deposition (kg)","lower_settled_kg"],["Sediment out (kg)","outlet_kg"]];
  $("summary").innerHTML=table("Whole hillsides · 7–13 January",names,measures.map(([n,k])=>[n,totals.map(r=>k==="peak_hour"&&r[k]!=null?time(r[k]):r[k])]));
  const bins=pair.map(r=>profile(r,t,.5)[i*100+j]);
  const rows=[["Section width (m)",widths],["End gradient (%)",pair.map(()=>grade(i,$("grade").value))],
    ["Surface crossing at end (m³)",q],["Hourly mean (L/s)",q.map(v=>v/3.6)],["Per meter of width (L/s/m)",q.map((v,k)=>v/3.6/widths[k])],
    ...labels.map((n,m)=>[n,cases.map(c=>c[m])])];
  const units=["kg","kg/m","kg/m²"];
  const pointRows=["Hour pickup","Hour deposition","Week pickup","Week deposition"].flatMap((n,m)=>units.map((u,b)=>[
    n+" ("+u+")",bins.map(({a,width})=>a[m]/[1,.5,.5*width][b])]));
  $("local").innerHTML=table(reach(i)+" · "+stamp,names,rows)+table(selected("station")+" · "+stamp+" and 7–13 January",names,pointRows);
  const series=pair.map(r=>profile(r,t,10));
  $("distance").innerHTML='<div class="plots">'+[0,1].map(k=>plot(series,k,names,stamp)).join("")+'</div>';
  exportsFor(pair,names,t);
  $("points").disabled=$("save").disabled=false;
}
function display(){
  show().catch(e=>{
    $("answer").textContent="Could not load this selection. Use a recent browser that supports compressed data or read the worked tables above.";
    console.error(e);
  });
}
function jump(t){
  if(t<0||t>167)return;
  $("day").value=Math.floor(t/24);
  $("hour").value=t%24;
  display();
}
$("prev").onclick=()=>jump(24*$("day").value+(+$("hour").value)-1);
$("next").onclick=()=>jump(24*$("day").value+(+$("hour").value)+1);
$("peak").onclick=()=>{$("storm").value="C6";jump(8)};
$("choices").onchange=e=>{
  if(e.target.id==="width")landscapes();
  if(e.target.id==="section")stations();
  display();
};
function start(){landscapes(true);stations(true);display()}
$("choices").onreset=()=>setTimeout(start,0);
$("app").hidden=false;
start();
