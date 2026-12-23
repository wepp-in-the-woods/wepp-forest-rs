const [options,data,tests,flush,gaps]=/*DATA*/;
const rules=['Retain','Finite','Class','Instant'];
const names=['Retain','Finite bulk','Finite by class','Instant'];
const plane=select('plane','Water history',options.filter(([k])=>k.endsWith('|0')));
const erode=select('erode','Fresh detachment',[['on','On'],['off','Off']]);
const choice=select('law','Release rule',[1,2,0,3].map(i=>[rules[i],names[i]]));
const sample=()=>data[value('plane')][value('erode')];
const note=t=>'<p class="note">'+t+'</p>';
const card=(t,x)=>'<div>'+t+'<strong>'+x+'</strong></div>';
const about='<small>Retain leaves stranded grains in place. Finite bulk uses available mass in donor proportions. Finite by class tracks Yalin shares, remaining room and donor exhaustion. Instant fills available room at the first eligible contact. All four keep settled mass on the bed.</small>';
const palette=['#047771','#b14e21','#4364a0'];
const legend=['First pulse','Second pulse','Local soil'];
function stacked(d){
 const max=Math.max(...rules.map(k=>d[k].totals[1]));
 return '<div class="key">'+legend.map((t,i)=>'<span><i style="background:'+palette[i]+'"></i>'+t+'</span>').join('')+'</div>'+
 rules.map((k,i)=>'<div class="line"><span>'+names[i]+'</span><div class="bars">'+d[k].sources.map((m,j)=>'<i style="background:'+palette[j]+';width:'+100*m/(max||1)+'%" title="'+legend[j]+' '+fmt(m,5)+' kg"></i>').join('')+'</div><strong>'+fmt(d[k].totals[1])+'</strong></div>').join('')+
 table(['Rule','First (kg)','Second (kg)','Local (kg)','Total (kg)'],rules.map((k,i)=>[names[i],...d[k].sources.map(x=>fmt(x,5)),fmt(d[k].totals[1],6)]));
}
function sizes(d){
 return "<h2>Particle classes in export (%)</h2>"+table(["Rule","Clay","Silt","Small aggregates","Large aggregates","Sand"],rules.map((k,i)=>[names[i],...d[k].bins.map(x=>d[k].totals[1]?fmt(100*x/d[k].totals[1],2):"—")]))+"<small>Percentages use the observed mass exported by each rule. A dash means zero export. Very small exports can still have a defined composition.</small>";
}
function summary(){
 const d=sample(),a=d.Finite,b=d.Class;
 return '<h2>What left the plane?</h2><div class="cards">'+card('Water out',fmt(a.phases[3][1]*1000)+' L')+card('Bulk minus class export',fmt(a.totals[1]-b.totals[1],5)+' kg')+card('Difference in fresh soil detached',fmt(Math.abs(a.totals[0]-b.totals[0]))+' kg')+'</div>'+
 '<h2>Export by origin (kg)</h2>'+stacked(d)+sizes(d)+
 '<h2>Inside the slope</h2>'+table(['Rule','Fresh (kg)','Gross release (kg)','Stranded (kg)','Settled (kg)','Peak R','Peak R out'],rules.map((k,i)=>[names[i],...[0,3,4,2,5,6].map(j=>fmt(d[k].totals[j],4))]))+about+
 note('Repeated release can count the same particle several times. R is estimated particle volume divided by water volume. Clean cases switch to clear water after the first pulse. Short and long gaps last 0.5 and 8 transit times. The clear patch begins with water over the third quarter of the plane.');
}
function phases(){
 const d=sample()[value('law')],p=d.peak,t=d.totals;
 return '<h2>Transfers and remaining stocks</h2>'+table(['Through','Time (s)','Water out (L)','Export (kg)','Released (kg)','Stranded (kg)','Mobile (kg)','Held (kg)'],d.phases.map((r,i)=>[['First pulse','Gap','Second pulse','Tail'][i],...r.map((x,j)=>fmt(j===1?1000*x:x,4))]))+
 '<small>Water out, export and release are cumulative. A continuous switch has zero gap.</small><div class="cards">'+card('Half of observed export',t[7]<0?'No export':fmt(t[7])+' s')+card('Last observed export',t[8]<0?'No export':fmt(t[8])+' s')+card('Observation limit',fmt(t[9])+' s')+'</div>'+
 note((t[8]===t[9]?'Sediment was still leaving at the stop. ':'')+(p[1]?'Peak internal R of '+fmt(t[5],5)+' occurred on strip '+p[1]+' at '+fmt(p[0])+' s with '+fmt(p[2],6)+' kg in '+fmt(1000*p[3],6)+' L.':'No mobile mineral observed.'))+about;
}
function clean(){
 const seq=value('seq'),metric=+value('metric');
 const rows=flush.filter(r=>r[0]===seq&&r[1]==='Finite').map(r=>{
   const b=flush.find(x=>x[0]===seq&&x[1]==='Class'&&x[2]===r[2]&&x[3]===r[3]);
   const v=x=>metric===1?x[5]/x[4]:x[5];
   return [r[2],r[3],r[4]*1000,v(r),v(b),v(r)-v(b)]
 });
 const max=Math.max(...rows.map(r=>r[3]));
 return '<h2>Loaded water followed by clear water</h2><p>1641 · 100 mm soil room with storage · Inert base · 19.632 kg supplied in the first pulse</p>'+
 '<div class="key"><span><i></i>Finite bulk</span><span><i class="alt"></i>Finite by class</span></div>'+
 table(['Strips','C','Out (L)',metric?'Mean (g/L)':'Export (kg)','Bulk','Class','Difference'],rows.map(r=>[r[0],r[1],fmt(r[2]),'<div class="mini" style="width:100%"><i style="width:'+100*r[3]/max+'%"></i><i class="alt" style="width:'+100*r[4]/max+'%"></i></div>',...r.slice(3).map(x=>fmt(x,5))]))+
 note('The first three rows hold the clock fixed. Compare the three 256-strip rows to change the clock alone. The mean is total exported mass divided by total outlet water over the observed window. The gap changes the volume of runoff.')+about;
}
function parcel(){
 const name=value('test');
 const groups=['Finite','Class','Clipped'];
 const cell=(rule,n)=>tests.find(t=>t[0]===rule&&t[1]===name&&t[2]===n);
 return '<h2>One second of contact, divided into equal parts</h2><p>One kilogram of tagged sediment under one cubic metre of clear water. The potential supply rate is 1 kg/s. Each subdivision uses the same parcel.</p>'+
 table(['Parts','Bulk (kg)','By class (kg)','Clip once (kg)','Fresh, by class (kg)'],[1,2,4,8,16,32,64].map(n=>[n,...groups.map(k=>fmt(cell(k,n)[3],7)),fmt(cell('Class',n)[4],7)]))+
 note('Clipping the request at the end of each step makes the answer depend on the clock. Resolving each class as it fills or runs out removes this dependence in this test. The plane runs use the resolved calculation.')+about;
}
function refinement(){
 const rows=gaps.filter(r=>r[0]===value('axis')&&r[1]===value('erode')&&r[2]===value('law'));
 return '<h2>Largest cumulative differences (kg)</h2><p>1641 · Two loaded pulses · Short gap · 100 mm soil room with storage</p>'+
 table(['Strips','C','Export','Settling','Release'],rows.map(r=>[r[3]+' → '+r[5],r[4]+' → '+r[6],fmt(r[7],6),fmt(r[8],6),fmt(r[9]??0,6)]))+
 note('Each maximum uses the entire accepted clock. Peaks may occur at different times. The fixed-clock grid comparison uses 17,408 steps. Retain never releases sediment.');
}
function strips(){
 const d=data[value('strip')].on;
 return '<h2>One strip with the original upstream load</h2><p>1641 · Two loaded pulses · 256 strips · Fresh detachment enabled</p>'+stacked(d)+table(['Rule','Gross release (kg)','Stranded (kg)','Peak R','Peak R out'],rules.map((k,i)=>[names[i],...[3,4,5,6].map(j=>fmt(d[k].totals[j],5))]))+note('Each strip receives the original upstream suspension, including concentrated parcels. The two isolated strips do not feed one another. The local soil column includes soil detached upstream.');
}
const panes=[
 ['Sources',plane+erode,summary],
 ['Timing',plane+erode+choice,phases],
 ['Clean water',select('seq','Switch',[['clear0','Continuous'],['clear','27.287 s gap']])+select('metric','Measure',[[0,'Export (kg)'],[1,'Mean (g/L)']]),clean],
 ['Single parcel',select('test','Substrate',[['split','Inert'],['compete','Erodible']]),parcel],
 ['Refinement',choice+erode+select('axis','Refine',[['space','Space'],['time','Time'],['joint','Both']]),refinement],
 ['Isolated strips',select('strip','Location',options.filter(([k])=>!k.endsWith('|0'))),strips]
];
