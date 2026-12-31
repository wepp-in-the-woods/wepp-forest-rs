"use strict";
const el = id => document.getElementById(id);
const {cases, runs, checks, bench} = JSON.parse(el("values").textContent);
const modes = ["rect", "flatwidth", "g2"];
const names = ["Rectangle", "Matched", "G2"];
const colors = ["#ab4606", "#172f39", "#00745d"];
const dashes = ["3 4", "", "10 3 2 3"];
const bands = ["#204a72", "#427f99", "#64b5b2", "#edbb66", "#bd781e"];
const sum = (rows,key) => rows.reduce((v,r)=>v+r[key],0);
const f = (x,n=2) => x.toFixed(n);
const diff = (x,n=2) => (x>0?"+":"")+f(x,n);
let site, cap, storm, current, hour=8;
function group(s=storm, c=site, k=cap) {
  return modes.map(a=>runs[[c.id,k,a,s].join("-")]);
}
function table(id, headings, rows) {
  const head = headings.map(h=>"<th scope='col'>"+h+"</th>").join("");
  const body = rows.map(([label,...row])=>"<tr><th scope='row'>"+label+"</th>"+
    row.map(x=>"<td>"+x+"</td>").join("")+"</tr>").join("");
  el(id).innerHTML="<table><thead><tr>"+head+"</tr></thead><tbody>"+body+"</tbody></table>";
}
function maps() {
  const [rect, matched, g2] = current;
  const fmtBand = i=>bands[Math.round((i-1)*4/(cap-1))];
  const w=Math.max(...site.x)+1, h=Math.max(...site.y)+1;
  let html=["rect","g2"].map((a,j)=>{
    const ids=site.labels[a+cap];
    const cells=ids.map((i,p)=>'<rect x="'+site.x[p]+'" y="'+site.y[p]+'" width=".96" height=".96" fill="'+fmtBand(i)+'"><title>OFE '+i+' · '+f(site.dist[p],1)+' m to channel</title></rect>').join("");
    return '<figure><figcaption>'+names[2*j]+' · north up</figcaption><svg role="img" aria-label="Mapped OFE assignments" viewBox="-1 -1 '+(w+2)+' '+(h+2)+'">'+cells+'</svg><small>Pixels per OFE · '+g2.bands.map((_,i)=>ids.filter(v=>v===i+1).length).join(" / ")+'</small></figure>';
  }).join("");
  const length=sum(g2.bands,"length"), wide=Math.max(...g2.bands.map(b=>b.width));
  let x=0;
  const plan=g2.bands.map((b,i)=>{
    const bw=b.length*290/length, bh=115*b.width/wide;
    const box='<rect x="'+(5+x)+'" y="'+(69-bh/2)+'" width="'+(bw-1)+'" height="'+bh+'" fill="'+fmtBand(i+1)+'"/><text text-anchor="middle" x="'+(5+x+bw/2)+'" y="147">'+f(b.width,1)+'</text>';
    x+=bw;
    return box;
  }).join("");
  const ref=115*matched.bands[0].width/wide;
  el("maps").innerHTML=html+'<figure><figcaption>G2 widths · m &nbsp; → toe</figcaption><svg viewBox="0 0 300 155" role="img" aria-label="G2 widths in routing order">'+plan+'<rect x="5" y="'+(69-ref/2)+'" width="290" height="'+ref+'" stroke="#172f39" stroke-dasharray="4 3" fill="none"/></svg><small>Dashed outline · matched width, '+f(matched.bands[0].width,1)+' m</small></figure>';
  el("geom").textContent="Modeled length changes from "+f(sum(rect.bands,"length"),1)+" to "+f(length,1)+" m. The mapped footprint covers "+f(site.pixels*.09)+" ha. The rectangle represents "+f(rect.area/10000,3)+" ha and G2 represents "+f(g2.area/10000,3)+" ha.";
  let left=length;
  table("geometry",["OFE","G2 distance to channel (m)","G2 pixels","Rect. length (m)","G2 length (m)","Rect. width (m)","G2 width (m)","Rect. slope (%)","G2 slope (%)"],
    g2.bands.map((b,i)=>{
      const a=rect.bands[i], far=left;
      left=Math.max(0,left-b.length);
      return [i+1,f(left,1)+" – "+f(far,1),site.labels["g2"+cap].filter(v=>v===i+1).length,...[a.length,b.length,a.width,b.width,a.slope,b.slope].map(v=>f(v,1))];
    }));
}
function chart(metric) {
  const svg=el(metric), x=i=>50+i*17.6;
  const max=Math.max(...Object.entries(runs).filter(([k])=>k.endsWith("-"+storm)).map(([,r])=>Math.max(...r[metric])));
  const scale=max?Number((max*1.05).toPrecision(3)):1;
  const y=v=>195-v/scale*168;
  let html="";
  for(let i=0;i<=4;i++){
    const v=i*scale/4;
    html+='<path d="M50 '+y(v)+'H455" stroke="#d3dfe1"/><text text-anchor="end" x="44" y="'+(y(v)+4)+'">'+f(v,scale>=50?0:scale>=1?1:3)+'</text>';
  }
  for(const i of [0,4,8,12,16,20,23]) html+='<text x="'+x(i)+'" y="218" text-anchor="middle">'+i+'h</text>';
  for(const j of [1,0,2]){
    const pts=current[j][metric].map((v,i)=>x(i)+","+y(v)).join(" ");
    html+='<polyline points="'+pts+'" fill="none" stroke="'+colors[j]+'" stroke-width="2.8" stroke-dasharray="'+dashes[j]+'"/>';
  }
  if(!max)html+='<text x="90" y="108">No export in these runs</text>';
  svg.innerHTML=html+'<path class="cursor" d="M0 20V195" stroke="#546b75" stroke-dasharray="3 2"/>';
  svg.onpointermove=svg.onpointerdown=e=>{
    const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    select(Math.round((point.x-50)/17.6));
  };
  svg.onkeydown=e=>{
    const next={ArrowRight:hour+1,ArrowLeft:hour-1,ArrowUp:hour+1,ArrowDown:hour-1,Home:0,End:23};
    if(Object.hasOwn(next,e.key)){e.preventDefault();select(next[e.key]);}
  };
}
function select(index) {
  hour=Math.min(23,Math.max(0,index));
  const lines=["q","l"].map(key=>{
    const plot=el(key);
    plot.querySelector(".cursor").setAttribute("transform","translate("+(50+hour*17.6)+" 0)");
    const text=current.map((r,i)=>names[i]+" "+f(r[key][hour],4)).join(" · ");
    plot.setAttribute("aria-valuenow",hour);
    plot.setAttribute("aria-valuetext","Hour "+hour+" · "+text+" mm/h");
    return text;
  });
  el("readout").innerHTML="Hour "+hour+"–"+(hour+1)+" · mm/h<br>Surface &nbsp; "+lines[0]+"<br>Lateral &nbsp; "+lines[1];
  const row=el("hours").querySelector("tbody").rows[hour];
  el("hours").querySelector("[aria-current]")?.removeAttribute("aria-current");
  row.setAttribute("aria-current","true");
  if(el("detail").open)el("hours").scrollTop=row.offsetTop-el("hours").querySelector("table").offsetTop-72;
}
function display(){
  site=cases[el("hill").selectedIndex];
  cap=Number(el("cap").value);
  storm=el("storm").value;
  current=group();
  const [a,b,c]=current;
  el("site").textContent=site.pixels+" evergreen pixels · WEPP hill "+site.wepp+" · "+site.soil+" · "+site.depth+" mm profile · bottom K "+site.kbottom+" mm/h.";
  el("finding").textContent="G2 minus rectangle on day seven · surface "+diff(c.surface-a.surface)+" mm, lateral "+diff(c.lateral-a.lateral)+" mm, sediment "+diff(c.load-a.load)+" kg. With length and slope held fixed, width alone changes surface export by "+diff(c.surface-b.surface)+" mm.";
  maps();
  chart("q");chart("l");
  table("totals",["Profile","Surface (mm)","Lateral (mm)","Peak (mm/h)","Return (mm)","Sediment (kg)","7 d surface (mm)","7 d lateral (mm)"],
    current.map((r,i)=>[names[i],...[r.surface,r.lateral,r.peak,r.ret,r.load,...r.week].map(v=>f(v))]));
  const cols=["Surface","Lateral"].flatMap(k=>names.map(n=>k+" · "+n));
  table("hours",["Hour start",...cols],c.q.map((_,i)=>[i,...["q","l"].flatMap(k=>current.map(r=>f(r[k][i],4)))]));
  table("days",["Day",...cols],c.days.map((_,i)=>[i+1,...[0,1].flatMap(k=>current.map(r=>f(r.days[i][k],3)))]));
  select(hour);
  const wet=group("wet"), dry=group("omit");
  table("omit",["Profile","Day 7 wet","Day 7 omitted","Added","7 d wet","7 d omitted","Added","7 d lateral added"],
    wet.map((r,i)=>{
      const o=dry[i];
      return [names[i],...[r.surface,o.surface,r.surface-o.surface,r.week[0],o.week[0],r.week[0]-o.week[0],r.week[1]-o.week[1]].map(v=>f(v,3))];
    }));
  const total=wet[2].week[0]-wet[0].week[0], base=dry[2].week[0]-dry[0].week[0];
  el("memory").textContent="Seven-day surface export · G2 minus rectangle is "+diff(total)+" mm with the pulse and "+diff(base)+" mm without it. The difference in response to the pulse is "+diff(total-base)+" mm.";
  const perBand=fn=>current.flatMap((r,j)=>r.bands.map((v,i)=>[names[j]+" · "+(i+1),...fn(v)]));
  table("water",["OFE","Area (m²)","Net rain (m³)","Runon (m³)","Infil. (m³)","Return (m³)","First hour","Surface out (m³)","Δ queue (m³)","Lateral in (m³)","Lateral out (m³)"],
    perBand(v=>[f(v.area,1),...[v.net,v.runon,v.entry,v.ret].map(x=>f(x)),v.first??"—",...[v.out,v.tout-v.tin,v.lin,v.lat].map(x=>f(x))]));
  table("stocks",["OFE","Opening (m³)","Δ soil (m³)","Net removal (m³)","Deep (m³)","Tile (m³)","Δ pond (m³)","Sed. in (kg)","Detached (kg)","Deposited (kg)","Out (kg)"],
    perBand(v=>["stock","delta","et","deep","tile","pond","sedin","det","dep","load"].map(k=>f(v[k],3))));
  table("contrast",["Hill","Shape","OFE cap","Surface total","Surface width","Lateral total","Lateral width","Surface total · "+(8-cap)+" OFEs"],
    cases.map(h=>{
      const [x,y,z]=group(storm,h), [u,,v]=group(storm,h,8-cap);
      return [h.id,h.kind+" "+h.position,cap,...[z.surface-x.surface,z.surface-y.surface,z.lateral-x.lateral,z.lateral-y.lateral,v.surface-u.surface].map(value=>diff(value,3))];
    }));
}
function cost(){
  el("bench").textContent="Wet sequence · five OFEs · one worker on "+bench.cpu+". Four untraced release runs per profile and hill, alternating order. Values are medians for a synthetic year including process startup.";
  let times=[0,0];
  table("cost",["Hill","Rect. wall (s)","G2 wall (s)","Ratio","Rect. CPU (s)","G2 CPU (s)","Rect. peak (MiB)","G2 peak (MiB)"],
    cases.map(h=>{
      const [a,b]=["rect","g2"].map(m=>bench.medians[h.id+"-5-"+m+"-wet"]);
      times[0]+=a[0];times[1]+=b[0];
      return [h.id,f(a[0],3),f(b[0],3),f(b[0]/a[0])+"×",f(a[1],3),f(b[1],3),f(a[2]/1024,1),f(b[2]/1024,1)];
    }));
  el("costnote").textContent="Summing the five median times gives "+f(times[0],3)+" s for rectangles and "+f(times[1],3)+" s for G2. The cost is uneven. These selected wet hills cannot predict basin throughput.";
}
el("export").onclick=()=>{
  const fields={area:"m2",length:"m",width:"m",slope:"pct",net:"m3",entry:"m3",runon:"m3",ret:"m3",first:"hour",out:"m3",tin:"m3",tout:"m3",lin:"m3",lat:"m3",stock:"m3",delta:"m3",tile:"m3",deep:"m3",et:"m3",pond:"m3",sedin:"kg",det:"kg",dep:"kg",load:"kg"};
  const hours=["surface","lateral"].flatMap(k=>current[0].q.map((_,i)=>k+"_h"+i+"_mm"));
  const header=["wbt_id","storm","cap","profile","ofe",...Object.entries(fields).map(([k,u])=>k+"_"+u),"toe_surface_mm","toe_lateral_mm","surface_7d_mm","lateral_7d_mm",...hours];
  const rows=current.flatMap((r,j)=>r.bands.map((b,i)=>[site.id,storm,cap,modes[j],i+1,...Object.keys(fields).map(k=>b[k]),r.surface,r.lateral,...r.week,...r.q,...r.l]));
  const csv=[header,...rows].map(row=>row.join(",")).join("\r\n")+"\r\n";
  const link=document.createElement("a");
  link.download=["peridot",site.id,storm,cap].join("-")+".csv";
  link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
cases.forEach(h=>el("hill").add(new Option(h.id+" · "+h.kind+" "+h.position,h.id)));
el("legend").innerHTML=names.map((n,j)=>'<span style="color:'+colors[j]+'">'+["····","━━","━·━"][j]+" "+n+"</span>").join("");
el("checks").textContent="All five water checks passed in every history. Maximum absolute whole-hill daily residual "+checks.hill_m3.toExponential(2)+" m³. Maximum day-seven element sediment residual "+checks.sediment_kg.toExponential(2)+" kg. The diagnostic build reproduced every production CSV byte for byte.";
for(const k of ["hill","cap","storm"])el(k).onchange=display;
cost();
display();

el("all").onclick=()=>{
  const link=document.createElement("a");
  link.download="forest-g2-hillslopes.json";
  link.href=URL.createObjectURL(new Blob([el("values").textContent],{type:"application/json"}));
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
