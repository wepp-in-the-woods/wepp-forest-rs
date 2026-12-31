'use strict';
const $=id=>document.getElementById(id), D=JSON.parse($('data').textContent);
const html=(id,s)=>$(id).innerHTML=s, value=id=>$(id).value;
const opt=(v,s)=>'<option value="'+v+'">'+s+'</option>';
const n=(x,d=1)=>x==null||!isFinite(x)?'—':Number(x).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=(x,d=1)=>(x>0?'+':'')+n(x,d);
const sum=a=>a.reduce((x,y)=>x+y,0),avg=a=>sum(a)/a.length,range=k=>Array.from({length:k},(_,i)=>i);
const models=['rect10','g210','rect25','g225'],all=[...models,'prior'];
const name={obs:'Observed',prior:'TOPAZ 75% · 30/1',rect10:'Rect 10/1',rect25:'Rect 25/1',g210:'G2 10/1',g225:'G2 25/1',rect:'Rectangular',g2:'G2',equal:'Equal width'};
const color=m=>m==='obs'?'#202e36':m.startsWith('rect')?'#b64d09':m.startsWith('g2')?'#007768':m==='prior'?'#495bb1':'#785399';
const dash=m=>m.endsWith('25')?'8 4':m==='prior'||m==='equal'?'3 4':'none';
function legend(id,which){
 html(id,which.map(m=>'<span><i class="swatch" style="border-color:'+color(m)+';border-top-style:'+(dash(m)==='none'?'solid':m==='prior'?'dotted':'dashed')+'"></i>'+name[m]+'</span>').join(''));
}
function table(id,headers,rows){
 html(id,'<div class="scroll" tabindex="0" role="region" aria-label="'+headers.join(', ')+'"><table><thead><tr>'+headers.map(t=>'<th scope="col">'+t+'</th>').join('')+'</tr></thead><tbody>'+rows.map(a=>'<tr><th scope="row">'+a[0]+'</th>'+a.slice(1).map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>');
}
function box(w,h,body,label){
 return '<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+label+'">'+body+'</svg>';
}
function rect(x,y,w,h,c){return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'"/>'}
function text(x,y,s,anchor='middle'){return '<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+s+'</text>'}
function chart(id,lines,labels,slider,wide=false){
 const w=wide&&innerWidth>780?980:480,h=wide&&innerWidth>780?272:215;
 const count=labels.length,top=Math.max(0,...Object.values(lines).flat().filter(Number.isFinite));
 const step=10**Math.floor(Math.log10(top||1)),max=top?Math.ceil(top/step*2)*step/2:1;
 const x=i=>55+(w-80)*i/(count-1),y=v=>h-32-(h-47)*v/max;
 let s=slider?rect(x(10.5),15,x(17.5)-x(10.5),h-47,'#e2efed'):'';
 for(let j=0;j<=4;j++){
  let v=max*j/4;
  s+=rect(55,y(v),w-80,1,'#d3dfe1')+text(49,y(v)+4,n(v,max<1?3:max<=10?2:1),'end');
 }
 const marks=slider?[0,4,8,11,14,17,21]:[0,2,4,6,8,10,11];
 for(let i of marks)s+=text(x(i),h-8,labels[i]);
 for(let [m,vs] of Object.entries(lines)){
  const points=vs.map((v,i)=>Number.isFinite(v)?(i===0||!Number.isFinite(vs[i-1])?'M':'L')+x(i)+','+y(v):'').join(' ');
  s+='<path d="'+points+'" fill="none" stroke="'+color(m)+'" stroke-width="'+(m==='obs'?3:2.4)+'" stroke-linejoin="round" stroke-dasharray="'+dash(m)+'"/>';
  if(m==='obs')vs.forEach((v,i)=>{if(Number.isFinite(v))s+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="3.6" fill="#202e36"/>'});
 }
 if(slider)s+=rect(x(+value(slider))-0.7,12,1.4,h-41,'#5d767d');
 html(id,box(w,h,s,$(id).previousElementSibling.textContent));
 if(!slider)return;
 function inspect(e){
  const r=$(id).getBoundingClientRect();
  const j=Math.max(0,Math.min(count-1,Math.round(((e.clientX-r.left)/r.width*w-55)/(w-80)*(count-1))));
  if(j!==+value(slider)){
   $(slider).value=j;
   $(slider).dispatchEvent(new Event('input'));
  }
 }
 $(id).onpointermove=e=>{if(e.pointerType==='mouse')inspect(e)};
 $(id).onclick=inspect;
}
function evidence(m,i,j){
 const a=D.details[m+'-'+i],k=a.planes.length;
 return a.planes.map((p,u)=>{
  const index=j*k+u;
  return {...p,cell:a.cells[index],...Object.fromEntries(a.columns.map((f,v)=>[f,a.values[index][v]]))};
 });
}
const local=['rect','equal','g2'];
function view(){
 const i=value('hill'),k=value('k'),j=+value('day'),date=value('storm');
 const offset=D.focus.indexOf(date)*22,info=D.selections.find(a=>a.hill==i);
 const dates=D.panels[date].date,labels=dates.map(t=>t.slice(5).replace('-','/'));
 $('when').textContent=dates[j];
 const groups=local.map(m=>evidence(m+k,i,offset+j));
 const cells=D.geo.maps[i],dim=groups.flat(),maxWidth=Math.max(...dim.map(p=>p.width));
 const maxLen=Math.max(...groups.map(g=>sum(g.map(p=>p.length))));
 const maxDepth=Math.max(...dim.map(p=>sum(p.cell.map(c=>c[0]))));
 const W=Math.max(...cells.map(p=>p[0]))+1,H=Math.max(...cells.map(p=>p[1]))+1;
 const scale=Math.min(284/W,115/H);
 const shade=f=>'hsl(166 49% '+(86-58*f)+'%)';
 const panels=groups.map((g,z)=>{
  const m=local[z],b=z===0?3:2,count=g.length;
  let s=rect(0,0,300,121,'#f0f4f5');
  for(let p of cells)s+=rect((300-scale*W)/2+scale*p[0],(120-scale*H)/2+scale*p[1],scale+.1,scale+.1,shade(p[b]/count));
  let xx=5;
  for(let p of g){
   let width=290*p.length/maxLen,height=60*p.width/maxWidth;
   s+=rect(xx,165-height/2,width-.3,height,shade(p.ofe/count));
   xx+=width;
  }
  s+=text(5,213,'Head','start')+text(150,213,n(sum(g.map(p=>p.length)),0)+' m →')+text(295,213,'Toe','end');
  g.forEach((p,u)=>{
   let y=226,w=290/count;
   for(const [dz,free,cap] of p.cell){
    let full=Math.min(1,Math.max(0,1-free/cap)),h=92*dz/maxDepth;
    s+=rect(5+u*w,y,w-1,h-.45,'hsl(205 65% '+(98-69*full)+'%)');
    y+=h;
   }
   s+=text(5+(u+.5)*w,337,p.ofe);
  });
  let t=g.at(-1);
  return '<article><b style="color:'+color(m)+'">'+name[m]+'</b>'+box(300,343,s,name[m]+' footprint, width and soil profile')+'<small>Toe '+n(t.width)+' m wide · '+n(t.area,0)+' m²<br>'+n(100*t.rock)+'% exposed rock · unit '+t.soil+'</small></article>';
 });
 html('maps',panels.join(''));
 for(let [id,key] of [['lateral','lin'],['return','soil_return']]){
  const series={};
  for(let m of local)series[m]=range(22).map(u=>{const t=evidence(m+k,i,offset+u).at(-1);return 1000*t[key]/t.area});
  chart(id,series,labels,'day');
 }
 table('detail',['Toe · '+dates[j],'Lateral in m³','In mm','Runon m³','Soil return m³','Rock return m³','Surface out m³','Lateral out m³','Pore space mm'],
  groups.map((g,j)=>{const t=g.at(-1);return [name[local[j]],n(t.lin,2),n(t.lin*1000/t.area,2),...[t.runon,t.soil_return,t.rock_return,t.out,t.lat].map(v=>n(v,2)),n(sum(t.cell.map(c=>c[1]))*(1-t.rock))]}));
 const flux=[],weekly=[],contributions=[];
 for(let m of local){
  const run=range(22).map(u=>evidence(m+k,i,offset+u));
  const area=sum(run[0].map(t=>t.area)),rows=run.slice(11,18);
  const scale=1000/area;
  const bars=[];
  for(const [u,t] of run[10].entries()){
   const total=field=>sum(rows.map(g=>g[u][field]));
   const available=sum(t.cell.map(c=>c[1]))*(1-t.rock)*t.area/1000;
   bars.push(scale*total('soil_return'));
   flux.push([name[m]+' · '+t.ofe,n(t.width),n(available),...['net','runon','lin','soil_return','rock_return','out','lat'].map(q=>n(total(q),2))]);
  }
  const terminal=(group,z)=>sum(group.map(g=>g.at(-1)[z]))*scale;
  const gross=(group,z)=>sum(group.flat().map(t=>t[z]))*scale;
  weekly.push([name[m],...[gross(run.slice(0,11),'net'),terminal(run.slice(0,11),'out'),gross(rows,'net'),gross(rows,'rock_return'),sum(bars),terminal(rows,'out'),terminal(rows,'lat')].map(v=>n(v,2))]);
  contributions.push(bars);
 }
 const highest=Math.max(...contributions.flat())||1;
 html('constriction','<div class="trio">'+contributions.map((values,z)=>{
   let graph='';
   for(let [u,value] of values.entries()){
    const dx=290/values.length,left=5+dx*u,h=value/highest*85;
    graph+=rect(left+1,105-h,dx-2,h,color(local[z]))+text(left+dx/2,100-h,n(value,2))+text(left+dx/2,123,u+1);
   }
   return '<figure><figcaption>'+name[local[z]]+' · mm over hill</figcaption>'+box(300,130,graph,'Mineral return by OFE')+'</figure>';
 }).join('')+'</div>');
 table('weekHill',['Water · mm','Prior 11 d net','Prior surface','Week net','Rock return','Soil return','Surface out','Lateral out'],weekly);
 table('fluxes',['m³ except width','Width m','Empty at start','Net liquid','Runon','Lateral in','Soil return','Rock return','Surface out','Lateral out'],flux);
 const rec=local.map(m=>D.hills.find(r=>r.case===m+k&&r.hill==i));
 table('controls',['Weekly mean','Toe area m²','Pore space at start mm','Lateral in m³','In mm','Soil return mm','Active days','Hill return mm','Surface out mm','Lateral out mm'],rec.map((r,j)=>[name[local[j]],n(r.toe,0),...[r.open_space,r.volume,r.loading,r.ret,r.toe_days,r.hill_return,r.surface,r.lateral].map(v=>n(v,2))]));
 const [r,e,g]=rec;
 html('comparison','<b>Hill '+i+' · WBT '+info.t+'.</b> Relative to equal width, G2 changes the volume of empty pores at the toe by '+signed((g.open_space*g.toe-e.open_space*e.toe)/1000)+' m³ at the start of a typical flood week. Toe return changes by '+signed((g.ret*g.toe-e.ret*e.toe)/1000)+' m³ and hill surface export by '+signed(g.surface-e.surface)+' mm. The full G2–rectangle surface difference is '+signed(g.surface-r.surface)+' mm.');
}
function groups(){
 const k=value('cohort'),rows=D.groups.filter(r=>r.model.endsWith(k));
 const data=[];
 for(let role of ['head','side'])for(let toe of ['lower','same','upper'])for(let m of ['rect','g2']){
  const r=rows.find(t=>t.model===m+k&&t.role===role&&t.toe===toe);
  if(r)data.push([role+' · '+({lower:'narrow',same:'mean',upper:'wide'})[toe]+' · '+name[m],r.n,n(r.loading),n(r.open_space),n(r.ret),n(r.toe_days,2),n(r.hill_return),n(r.surface),n(r.lateral)]);
 }
 table('groups',['G2 shape · model','Hills','Lateral in mm','Open mm','Return mm','Active days','Hill return mm','Surface mm','Lateral mm'],data);
}
function setEvents(reset){
 const old=reset?D.focus[0]:value('event');
 html('event',D.events.filter(e=>e.model==='g210'&&(value('scope')==='all'||e.autumn)).map(e=>opt(e.date,e.date+' · '+n(e.obs)+' m³/s'+(e.estimated?' *':''))).join(''));
 $('event').value=old&&Array.from($('event').options).some(o=>o.value===old)?old:D.focus[0];
 flood();
}
function enabled(){
 return ['obs',...models.filter(m=>value('show')==='both'||m.endsWith(value('show'))),...($('prior').checked?['prior']:[])];
}
function flood(){
 const stamp=value('event'),a=D.panels[stamp],which=enabled(),j=+value('cursor');
 legend('legend',which);
 const labels=a.date.map(s=>s.slice(5).replace('-','/'));
 const lines=key=>Object.fromEntries(which.filter(m=>m==='obs'?key==='q':a[m][key]?.some(Number.isFinite)).map(m=>[m,m==='obs'?a.obs:a[m][key]]));
 chart('q',lines('q'),labels,'cursor',true);
 html('readout','<strong>'+a.date[j]+'</strong>'+(a.estimated[j]?' · estimated USGS':'')+'<br>'+which.map(m=>'<span style="color:'+color(m)+'">'+name[m]+' '+n((m==='obs'?a.obs:a[m].q)[j],2)+'</span>').join(' · ')+' m³/s');
 const paths=[['surface','Surface export'],['lateral','Lateral export'],['soil_return','Internal mineral return'],['rock_return','Internal exposed-rock return'],['base','Shallow spring'],['spill','Shallow overflow']].filter(([key])=>Object.keys(lines(key)).length);
 if($('component').dataset.count!==String(paths.length)){
  html('component',paths.map(([key,title])=>'<figure><figcaption>'+title+' · mm/day</figcaption><div id="p-'+key+'"></div></figure>').join(''));
  $('component').dataset.count=paths.length;
 }
 for(const [key] of paths)chart('p-'+key,lines(key),labels,'cursor');
 const rows=D.events.filter(e=>e.date===stamp),e=rows[0];
 const raw=[['Observed',n(e.obs,2),n(e.obs,2),'0',n(e.obs7/1e6,3),'—',n(e.obs3/1e6,3),e.obs_days,'—']];
 for(let m of which.slice(1)){
  const r=rows.find(e=>e.model===m);
  raw.push([name[m],n(r.same,2),n(r.best,2),signed(r.lag,0),n(r.sim7/1e6,3),signed(100*(r.sim7/r.obs7-1))+'%',n(r.sim3/1e6,3),r.sim_days,n(r.outlet_t,2)]);
 }
 table('eventTable',['Flood week','Center m³/s','Best ±1 d m³/s','Lag d','Volume Mm³','Bias','Next 3 d Mm³','Days ≥½','Outlet t'],raw);
 html('eventNote','Mm³ = million cubic metres. '+e.estimated+' estimated gauge days in this week. * indicates an affected event. '+(e.autumn?'Internal return plots use WBT profiles only.':'Daily process panels are available for autumn events.')+' Select a point or use the date slider for daily flow.');
}
function scores(){
 const z=D.floods.filter(r=>r.group===value('mask')),e=z[0];
 const rows=[['Observed · '+e.count+' weeks','—','—','—','—','—',n(e.observed_days,2),'—','—']];
 for(let m of all){
  const t=z.find(r=>r.model===m);
  rows.push([name[m],signed(t.volume_pct)+'%',signed(t.same_pct)+'%',signed(t.recession_pct)+'%',t.on_day,t.misses,n(t.sim_days,2),n(t.mae,2),n(t.shape,3)]);
 }
 table('scores',['Series','Volume bias','Peak bias','Recession bias','Peak on day','Misses','Days ≥½','MAE m³/s','Shape error'],rows);
}
function annual(){
 const period=value('year'),mean=(m,k)=>avg(D.annual.filter(a=>a.model===m&&(period==='all'||a.year==period)).map(r=>r[k]));
 table('annual',['Water · mm','Precip.','ET','Surface','Lateral','Recharge','Spring','Overflow','Deep loss','Gauge','Δ soil stock'],all.map(m=>[name[m],...['P','ET','surface','lateral','recharge','base','spill','seep','gauge','change_soil'].map(k=>n(mean(m,k)))]));
 table('sediment',['Sediment · t','Hills to channels','Outlet','Mean of annual daily maxima'],all.map(m=>[name[m],...['hills_t','outlet_t','max_t'].map(k=>n(mean(m,k),2))]));
}
function exchange(){
 const sample=D.exchanges.filter(e=>e.window===value('part')&&(value('balanceEvent')==='all'||e.date===value('balanceEvent')));
 const mean=(m,k)=>avg(sample.filter(r=>r.model===m).map(r=>r[k]));
 const rows=models.map(m=>[name[m],...['opening_free','net','soil_in','soil_back','surface_change','out','lateral','closing_free'].map(k=>n(mean(m,k),2)),n(mean(m,'active'))+'%']);
 table('balance',['Basin · mm','Open space','Net liquid','Intake','Soil return','Δ surface','Surface out','Lateral out','End space','Active area'],rows);
 const diff=(k,v)=>mean('g2'+k,v)-mean('rect'+k,v);
 html('reason',['10','25'].map(k=>'<b>'+k+'/1</b> · G2 changes surface export by '+signed(diff(k,'out'),2)+' mm. Contributions in mm are '+signed(diff(k,'net'),2)+' from local liquid, '+signed(-diff(k,'soil_in'),2)+' from changed intake, '+signed(diff(k,'soil_back'),2)+' from mineral return and '+signed(-diff(k,'surface_change'),2)+' from surface storage.').join('<br>'));
}
function report(){
 const main=D.floods.filter(r=>r.group==='autumn');
 const f=m=>main.find(v=>v.model===m);
 const metrics=[['840 hills','One common WBT watershed'],['23 autumn floods','Seven-day windows with daily observations'],[signed(f('g210').volume_pct)+'%','G2 10/1 autumn volume bias']];
 html('overview',metrics.map(([a,b])=>'<article><b>'+a+'</b>'+b+'</article>').join(''));
 html('lead',D.notes.lead);
 html('pattern',D.notes.pattern);
 html('interaction',D.notes.interaction);
 html('sedNote',D.notes.sediment);
 table('geometry',['Footprint','OFEs','Median length m','More than one soil','Rock share','Area km²'],D.geo.profiles.map(g=>[name[g.profile],n(g.ofes,0),n(g.length),g.heterogeneous,n(g.rock_pct,3)+'%',n(g.area/1e6,5)]));
 const changes=[];
 for(let k of ['10','25']){
  const ev=m=>D.events.filter(e=>e.model===m+k&&e.autumn);
  const a=ev('rect'),b=ev('g2');
  const diff=x=>b.map((row,j)=>row[x]-a[j][x]);
  const count=x=>diff(x).filter(v=>v>0).length+'/23';
  changes.push([k+'/1',signed(avg(diff('soil_return'))),signed(avg(diff('surface'))),signed(avg(diff('lateral'))),signed(avg(diff('same')),2),count('same'),count('sim7'),diff('mae').filter(v=>v<0).length+'/23']);
 }
 table('paired',['G2 − rectangle','Return mm','Surface mm','Lateral mm','Center m³/s','Higher center','Greater volume','Lower MAE'],changes);
 const labels='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
 legend('yearLegend',['obs',...all]);
 const monthly=(m,key)=>D.monthly.filter(r=>r.model===m).map(t=>t[key]);
 chart('monthly',{obs:monthly('rect10','obs'),...Object.fromEntries(all.map(m=>[m,monthly(m,'q')]))},labels);
 chart('space',Object.fromEntries(all.map(m=>[m,monthly(m,'remaining')])),labels);
 table('fit',['Daily fit','NSE','KGE','Volume bias','Summer bias','Low-week MAE m³/s'],D.scores.filter(s=>s.sample==='all').map(s=>[name[s.model],n(s.nse,3),n(s.kge,3),signed(s.bias_pct)+'%',signed(s.summer_pct)+'%',n(s.low_week_mae,3)]));
 table('sources',['1980–2003 totals','Hill input t','Hill-origin export t','Channel-origin export t','Closing bed t'],D.audits.map(r=>[name[r.model],n(r.input_hill_kg/1000,0),n(r.export_hill_kg/1000,0),n(r.export_channel_kg/1000,0),n(r.final_bed_t,0)]));
 const sci=t=>t.toExponential(2);
 table('audits',['Max absolute residual','Hill m³','Gauge m³','Reach bed kg','Network kg','Class kg'],D.audits.map(r=>[name[r.model],sci(r.hill_resid),sci(r.max_basin_m3),sci(r.max_reach_bed_error_kg),sci(r.max_network_error_kg),sci(r.max_class_error_kg)]));
 table('perf',['Performance','Hill wall h','Hill CPU h','Hill p95 CPU s','Hill RSS MiB','Route wall s','Route CPU s','Route MiB'],D.performance.map(r=>[name[r.model],n(r.wall/3600,2),n(r.cpu/3600,2),n(r.p95),n(r.peak),n(r.routing_s),n(r.routing_cpu),n(r.routing_mib,0)]));
}
function download(file,body,type){
 const u=URL.createObjectURL(new Blob([body],{type})),a=document.createElement('a');
 a.href=u;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
}
$('all').onclick=()=>download('cedar-4b.json',JSON.stringify(D),'application/json');
$('csv').onclick=()=>{
 const a=D.panels[value('event')];
 let rows=[['date','usgs_m3_s','estimated',...all.map(m=>m+'_m3_s')]];
 a.date.forEach((date,i)=>rows.push([date,a.obs[i],a.estimated[i],...all.map(m=>a[m].q[i])]));
 download('cedar-'+value('event')+'.csv',rows.map(r=>r.join(',')).join('\n')+'\n','text/csv');
};
html('hill',D.selections.map(e=>opt(e.hill,e.hill+' · '+e.kind)).join(''));
html('storm',D.focus.map(d=>opt(d,d)).join(''));
$('year').insertAdjacentHTML('beforeend',range(22).map(i=>opt(1982+i,1982+i)).join(''));
for(let id of ['hill','storm','k','day'])$(id).oninput=view;
$('scope').oninput=()=>setEvents(false);
for(let id of ['event','show','prior','cursor'])$(id).oninput=flood;
$('cohort').oninput=groups;
$('year').oninput=annual;
$('mask').oninput=scores;
legend('localLegend',local);
$('balanceEvent').insertAdjacentHTML('beforeend',D.events.filter(e=>e.autumn&&e.model==='g210').map(e=>opt(e.date,e.date)).join(''));
$('part').oninput=exchange;
$('balanceEvent').oninput=exchange;
report();view();groups();exchange();setEvents(true);scores();annual();
