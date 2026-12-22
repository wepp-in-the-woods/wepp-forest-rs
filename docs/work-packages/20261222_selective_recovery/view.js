const [laws,base,runs,curves,[T,Q,S]]=/*DATA*/;
const names=['Bulk','Parent','Initial','Updated'], colors=['#315481','#b04718','#08736c','#84529a'];
const deposit=select('blend','Deposit',[['coarse','Large aggregate rich'],['fine','Small aggregate rich']]);
const order=select('order','Loaded feed',[['early','First'],['late','Last'],['middle','Centered · reserved']]);
const rate=select('rate','Rate',[[1,'Reference'],[.5,'Half'],[2,'Double']]);
const access=select('access','Accessible',[[1,'100%'],[.5,'50%'],[.25,'25%']]);
const settings=deposit+order+rate+access;
const grids=[[128,512],[64,512],[256,512],[128,256],[128,1024],[128,128],[256,256],[512,512]];
const grid=select('grid','Strips / steps per transit',grids.map((a,i)=>[i,a.join(' / ')]));
const addr=(law,g=base)=>[value('blend'),value('order'),value('rate'),value('access'),...g,law].join('|');
const rows=(g=base)=>laws.map(k=>runs[addr(k,g)]);
const note=s=>'<p class="note">'+s+'</p>';
const tag=i=>'<i style="background:'+colors[i]+';width:12px;height:12px;margin-right:6px"></i>'+names[i];
const pct=x=>(100*x).toFixed(2)+'%';
const info='<small>Bulk takes grains in remaining bed proportions. The other rules use Yalin shares from the parent soil, the initial deposit or the remaining deposit at each step. All use the same total capacity. The deposit contains 19.632 kg, the loaded feed adds 9.816 kg and the carrier stays at 9.817 L/s.</small>';
const clock='<small>128 strips · 512 steps per transit · One transit lasts 54.574 s. The feed runs for one transit during the first two. Flow continues with clear water through four transits.</small>';
function summary(){
 const d=rows(),scale=100;
 return '<h2>Small aggregates in the first quarter of tagged export</h2><p>The first quarter ends when 25% of the observed deposit mass leaving the plane has passed. Each rule reaches that point at its own time.</p>'+
 laws.map((_,i)=>'<div class="line"><span>'+names[i]+'</span><div class="track" style="position:relative"><i style="background:'+colors[i]+';width:'+scale*d[i][0]+'%"></i><b style="position:absolute;top:-2px;bottom:-2px;width:2px;background:#132d40;left:'+scale*d[i][9]+'%"></b></div><strong>'+pct(d[i][0])+'</strong></div>').join('')+
 '<small>Bars use a 0–100% scale. The dark mark shows the small aggregate share over the full observation window.</small>'+
 '<h2>Where the tagged mass went</h2>'+table(['Rule','Export (kg)','Mobile (kg)','Accessible bed (kg)','First 25% ends (s)','Full share'],d.map((r,i)=>[tag(i),fmt(r[1]),fmt(r[2]),fmt(r[3]),fmt(r[7]),pct(r[9])]))+
 (value('access')==='1'?'<p>The entire deposit was accessible.</p>':'<p>Another '+fmt(S*(1-value('access')))+' kg was inaccessible throughout.</p>')+info+note('Updating shares raises the early fraction above bulk by '+fmt((d[3][0]-d[0][0])*100,2)+' percentage points. The two exported masses agree at the displayed precision. These controlled runs test sensitivity. A field choice remains open.')+clock;
}
function history(){
 const z=+value('metric'), v=T*Q/16;
 const measure=a=>[a[2]/v,a[3]/v,a[0]/v,(a[0]+a[1])/v,a[4]/v,a[5]][z];
 const data=laws.map(l=>curves[addr(l)].map(measure));
 const max=Math.max(...data.flat()),x=t=>52+610*t/4,y=m=>214-170*m/(max||1);
 const start={early:0,middle:.5,late:1}[value('order')];
 const graph='<div class="plot"><svg role="img" aria-label="Four recovery rules over four transit times" viewBox="0 0 700 264">'+
 '<rect x="'+x(start)+'" width="152.5" y="35" height="179" fill="#f7efdb"/><text x="'+(x(start)+8)+'" y="24" font-size="13">Loaded at inlet</text>'+
 [0,.25,.5,.75,1].map(f=>'<path d="M52 '+y(f*max)+'H662" stroke="#d4dcda"/><text x="45" text-anchor="end" y="'+(y(f*max)+5)+'" font-size="13">'+fmt(f*max,1)+'</text><text x="'+x(4*f)+'" text-anchor="middle" y="239" font-size="14">'+fmt(T*f*4,1)+' s</text>').join('')+
 data.map((a,i)=>'<polyline points="'+a.map((m,j)=>x((j+(z===5?1:.5))/16)+','+y(m)).join(' ')+'" stroke="'+colors[i]+'" fill="none" stroke-width="2.5" stroke-dasharray="'+['none','9 3','4 2','2 2'][i]+'"/>').join('')+'</svg></div>';
 return '<h2>'+el('metric').selectedOptions[0].textContent+'</h2><div class="key">'+laws.map((_,i)=>'<span>'+tag(i)+'</span>').join('')+'</div>'+graph+'<small>Concentrations are 3.411 s means plotted at sample centers. Accessible bed mass is measured at interval ends. Curves coincide when predictions agree.</small>'+
 table(['Rule','1% out (s)','50% out (s)','Max sample','Peak all sediment (g/L)'],rows().map((r,i)=>[tag(i),fmt(r[4]),fmt(r[5]),fmt(Math.max(...data[i])),fmt(r[6])]))+
 note('Passage times use tagged export within the observation window. The last column gives the highest total concentration on the native clock. Inlet changes take time to reach the outlet.')+clock;
}
function sampling(){
 const d=rows(grids[value('grid')]),i=value('bins')==='16'?10:13;
 const margin=Math.min(...d.slice(1).map(r=>r[i]))-d[0][i+2];
 return '<h2>Can the sampling interval hide sorting?</h2><p>Small aggregate share of tagged mass in the first quarter of export. A sample spanning the quarter boundary may contain grains on either side of it.</p>'+
 table(['Rule','Lower','Pooled','Upper','Native','Fixed time'],d.map((r,j)=>[tag(j),pct(r[i]),pct(r[i+1]),pct(r[i+2]),pct(r[0]),r[16]<0?'—':pct(r[16])]))+
 note((margin>0?'The lowest selective bound exceeds the upper bulk bound by '+fmt(100*margin,2)+' percentage points.':'Bounds overlap for at least one selective rule.')+' The bounds allow any order of grains within the crossing sample and assume perfect class and tracer measurements.')+
 '<p>Pooled assumes uniform mixing within the sample. Native uses the actual accepted steps. Fixed time collects all tagged sediment from 1 to 1.25 transits after the start.</p>'+info;
}
function resolution(){
 const idx=+value('compare');
 const display=r=>idx===0?pct(r[0]):fmt(r[idx],4);
 return '<h2>'+el('compare').selectedOptions[0].textContent+'</h2>'+table(['Strips','Steps / transit',...names],grids.map(g=>[...g,...rows(g).map(display)]))+
 note('Compare the first three rows at one clock. Compare the three 128-strip runs with 256, 512 and 1,024 steps to isolate the clock. The last three rows shift one whole cell per step. Fractional shifts spread a sharp front across cells and advance the first positive trace.')+info;
}
const panes=[
 ['Early sorting',settings,summary],
 ['Through time',settings+select('metric','Measure',[[0,'Tagged small aggregates (g/L)'],[1,'Tagged large aggregates (g/L)'],[2,'All tagged grains (g/L)'],[3,'Total concentration (g/L)'],[4,'All small aggregates (g/L)'],[5,'Accessible bed (kg)']]),history],
 ['Sampling',settings+grid+select('bins','Sample interval',[[32,'1.705 s'],[16,'3.411 s']]),sampling],
 ['Refinement',settings+select('compare','Measure',[[0,'Early small aggregate share'],[1,'Tagged export (kg)'],[3,'Accessible bed left (kg)'],[8,'First trace (s)'],[4,'1% passage (s)'],[5,'50% passage (s)']]),resolution]
];
