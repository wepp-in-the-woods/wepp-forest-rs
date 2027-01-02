"use strict";
const $ = id => document.getElementById(id);
const records = JSON.parse($("records").textContent);
const widths = {
  equal: [100,100,100,100,100,100],
  inward: [150,130,110,90,70,50],
  outward: [50,70,90,110,130,150]
};
const labels = {equal:"Rectangle",inward:"Narrowing",outward:"Widening"};
const empty = [0,0,0,0,0,0,0,null,null,null,null,null,[]];

const hour = i => String(i).padStart(2,"0")+":00";
const when = t => (7+Math.floor(t/24))+" Jan "+hour(t%24)+"–"+hour(t%24+1);
const fmt = x => x == null ? "Unavailable" :
  typeof x !== "number" ? x : x === 0 ? "0" :
  Math.abs(x)<.001 ? x.toExponential(2) : x.toLocaleString("en-US",{maximumFractionDigits:3});
function choices(id, pairs, initial) {
  for (const [v,name] of pairs) $(id).add(new Option(name,v,v===initial,v===initial));
}
const list = (n, render) => Array.from({length:n},(_,i)=>[i, render(i)]);
choices("first",Object.entries(labels),"equal");
choices("second",Object.entries(labels),"inward");
choices("day",list(7,i=>String(7+i)),0);
choices("hour",list(24,i=>hour(i)+"–"+hour(i+1)),6);
choices("reach",list(6,i=>i*50+"–"+(i+1)*50+" m"),5);
choices("station",list(101,i=>i/2+" m"),100);

function download(name, rows) {
  const text = rows.map(row=>row.map(cell=>'"'+String(cell??"Unavailable").replaceAll('"','""')+'"').join(",")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text],{type:"text/csv;charset=utf-8"}));
  a.download = name+".csv";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
$("worked").hidden=false;
$("worked").onclick=()=>{
  const rows=[["Table","Row","Measure","Value"]];
  for (const table of document.querySelectorAll("article table")) {
    const headings=table.rows[0].cells;
    for (const r of table.tBodies[0].rows) {
      for (let j=1;j<headings.length;j++) rows.push([table.caption.textContent,r.cells[0].textContent,headings[j].textContent,r.cells[j].textContent.replaceAll(",","")]);
    }
  }
  download("worked-example",rows);
};

function draw(series, title, selected) {
  const max = Math.max(...series.flat()) || 1;
  let svg='<svg viewBox="0 0 410 226" role="img" aria-label="'+title+'">';
  svg+='<text x="80" y="17">Sediment leaving each section (kg)</text>';
  const y = v=>176-138*v/max;
  const x = i=>80+51*(i+1);
  for(const v of [0,max/2,max]){
    svg+='<path stroke="#b6caca" d="M80 '+y(v)+'H386"/><text text-anchor="end" x="75" y="'+(y(v)+4)+'">'+Number(v.toPrecision(2))+'</text>';
  }
  svg+='<path stroke="#435b67" stroke-dasharray="2 3" d="M'+x(selected)+' 27V176"/>';
  for(let i=-1;i<6;i++) svg+='<text x="'+x(i)+'" y="197" text-anchor="middle">'+(i+1)*50+'</text>';
  for (const [k,values] of series.entries()) {
    const color=k?"#006755":"#ab4606";
    const coords=values.map((v,i)=>x(i)+","+y(v)).join(" ");
    svg+='<polyline fill="none" stroke="'+color+'" stroke-width="3" stroke-dasharray="'+(k?"8 4":"none")+'" points="'+coords+'"/>';
    for(const [i,v] of values.entries()){
      svg+=k?'<rect width="8" height="8" fill="'+color+'" x="'+(x(i)-4)+'" y="'+(y(v)-4)+'"/>':'<circle r="6" fill="'+color+'" cx="'+x(i)+'" cy="'+y(v)+'"/>';
    }
  }
  return '<figure><figcaption>'+title+'</figcaption>'+svg+'<text x="215" y="219" text-anchor="middle">Distance from divide (m) → outlet</text></svg></figure>';
}

function update(){
  const t=24*Number($("day").value)+Number($("hour").value);
  const i=Number($("reach").value), j=Number($("station").value);
  const shapes=[$("first").value,$("second").value];
  const names=shapes.map((w,k)=>labels[w]+(shapes[0]===shapes[1]?" "+(k+1):""));
  const pair=shapes.map(w=>records[$("mode").value+"/"+[$("grade").value,w,$("cover").value,$("storm").value].join("-")]);
  const read=(k,n,h=t)=>pair[k].rows[6*h+n]||empty;
  // A return becomes a transfer when the next section receives it.
  const volume=(k,n,h=t)=>n===5 ? read(k,n,h)[0]+read(k,n,h)[1] : read(k,n+1,h)[2];
  const both=fn=>[0,1].map(k=>fn(k,read(k,i),widths[shapes[k]][i]));
  const section=i*50+"–"+(i+1)*50+" m";
  const location=50*i+j/2;
  const context=["storm","cover","grade","mode"].map(id=>$(id).selectedOptions[0].text);
  const summary=both((k,a,w)=>names[k]+" ("+w+" m wide) sent "+fmt(a[6])+" kg past "+(i+1)*50+" m and "+fmt(pair[k].total[3])+" kg out this week.");
  $("answer").textContent=context.join(", ")+". "+when(t)+", "+section+", point at "+location+" m. "+summary.join(" ");
  $("prev").setAttribute("aria-disabled",t===0);
  $("next").setAttribute("aria-disabled",t===167);
  const csv=[["Weather","Cover","Gradient","Schedule","Hour","Section","Point (m)","Table","Measure",...names]];
  function table(title, rows, selected=-1, scope="section") {
    let html='<div class="scroller" role="region" aria-label="'+title+'" tabindex="0"><table><caption>'+title+'</caption><thead><tr><th scope="col">Measure</th>'+names.map(n=>'<th scope="col">'+n+'</th>').join("")+'</tr></thead><tbody>';
    for(const [n,[label,values]] of rows.entries()){
      const coords = scope==="week" ? ["7–13 Jan","",""] :
        selected>=0 ? [when(t),n*50+"–"+(n+1)*50+" m",(n+1)*50] :
        [when(t),section,scope==="point"?location:""];
      csv.push([...context,...coords,title,label,...values]);
      html+='<tr'+(n===selected?' class="pick"':'')+'><th scope="row">'+label+'</th>'+values.map(v=>'<td>'+fmt(v)+'</td>').join("")+'</tr>';
    }
    return html+'</tbody></table></div>';
  }
  function peak(k) {
    const value=pair[k].total[4];
    if (!value) return "No flow";
    const h=Array.from({length:168},(_,h)=>volume(k,5,h)/3.6);
    return when(h.indexOf(Math.max(...h)));
  }
  let first="Both hillsides passed the same surface volumes to the nearest liter at all six boundaries.";
  for(let n=0;n<168*6;n++){
    const volumes=both(k=>volume(k,n%6,Math.floor(n/6)));
    if(Math.round(volumes[0]*1000)!==Math.round(volumes[1]*1000)){
      first="First difference in hourly surface volume to the nearest liter, "+when(Math.floor(n/6))+" at "+(n%6+1)*50+" m. "+names[0]+" passed "+fmt(volumes[0])+" m³ and "+names[1]+" passed "+fmt(volumes[1])+" m³.";
      const start=50*(n%6);
      csv.push([...context,when(Math.floor(n/6)),start+"–"+(start+50)+" m",start+50,"First difference","Surface volume (m³)",...volumes]);
      break;
    }
  }
  let html='<p>'+first+'</p>'+table("Outlet and hillslope totals · 7–13 January",[
    ["Outlet water (m³)",both(k=>pair[k].total[0])],
    ["Highest hourly mean (L/s)",both(k=>pair[k].total[4]*1000)],
    ["First peak hour",both(peak)],
    ["Hillslope gain (kg)",both(k=>pair[k].total[1])],
    ["Hillslope loss (kg)",both(k=>pair[k].total[2])],
    ["Outlet sediment (kg)",both(k=>pair[k].total[3])]
  ],-1,"week");
  const title="Sediment by section end (kg) · "+when(t);
  const series=both(k=>Array.from({length:6},(_,n)=>read(k,n)[6]));
  const boundaries=list(6,n=>(n+1)*50+" m").map(([n,s])=>[s+(n===i?" · selected":""),both(k=>series[k][n])]);
  html+='<p><b class="a">● '+names[0]+' · solid</b> &nbsp; <b class="b">■ '+names[1]+' · dashed</b>. Dotted line marks the selected section end.</p>';
  html+='<div class="pair">'+draw(series,title,i)+table(title,boundaries,i)+'</div>';
  html+=table("Width across each section (m)",boundaries.map(([s],n)=>[n*50+"–"+s,both(k=>widths[shapes[k]][n])]),i);
  $("overview").innerHTML=html;
  $("detail").textContent=when(t)+" · "+section;
  html="";
  html+=table("Water and soil at the selected section",[
    ["Water from upslope (m³)",both((k,a)=>a[2])],
    ["Direct runoff out (m³)",both((k,a)=>a[0])],
    ["Soil return (m³)",both((k,a)=>a[1])],
    ["Boundary volume (m³)",both(k=>volume(k,i))],
    ["Discharge (L/s)",both(k=>volume(k,i)/3.6)],
    ["Flow per meter (L/s per m)",both((k,a,w)=>volume(k,i)/3.6/w)],
    ["End gradient (%)",both(()=>30+({straight:0,concave:-1,convex:1}[$("grade").value])*(40*(i+1)/6-20))],
    ["Water depth in rills (mm)",both((k,a)=>a[7])],
    ["Shear stress (Pa)",both((k,a)=>a[8])],
    ["Critical stress (Pa)",both((k,a)=>a[9])],
    ["Sediment in (kg)",both((k,a)=>a[3])],
    ["Section gain (kg)",both((k,a)=>a[4])],
    ["Gain per length (kg/m)",both((k,a)=>a[4]/50)],
    ["Gain per area (kg/m²)",both((k,a,w)=>a[4]/(50*w))],
    ["Section loss (kg)",both((k,a)=>a[5])],
    ["Loss per length (kg/m)",both((k,a)=>a[5]/50)],
    ["Loss per area (kg/m²)",both((k,a,w)=>a[5]/(50*w))],
    ["Sediment out (kg)",both((k,a)=>a[6])],
    ["End capacity (kg)",both((k,a)=>a[10])]
  ]);
  function station(n){
    return [["Load (kg)",both((k,a)=>a[12][n]?.[0])],["Capacity (kg)",both((k,a)=>a[12][n]?.[1])],
      ["Change since previous point (kg)",both((k,a)=>n && a[12].length ? a[12][n][0]-a[12][n-1][0]:null)]];
  }
  html+=table("Point "+location+" m from divide · "+j/2+" m into section",station(j),-1,"point");
  for(let n=0;n<=100;n++) for(const [label,values] of station(n)) csv.push([...context,when(t),section,50*i+n/2,"All points",label,...values]);
  $("details").innerHTML=html;
  $("save").onclick=()=>download("hillslope-selection",csv);
}
function advance(delta){
  const t=24*Number($("day").value)+Number($("hour").value)+delta;
  if(t<0||t>=168) return;
  $("day").value=Math.floor(t/24);
  $("hour").value=t%24;
  update();
}
$("prev").onclick=()=>advance(-1);
$("next").onclick=()=>advance(1);
$("inputs").onchange=update;
$("inputs").onreset=()=>setTimeout(update,0);
$("tool").hidden=false;
update();
$("answer").setAttribute("role","status");
