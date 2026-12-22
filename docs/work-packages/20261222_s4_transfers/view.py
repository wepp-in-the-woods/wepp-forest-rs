"""Render a single offline page for the controlled clock test."""

import csv
import json
import sys
from pathlib import Path

with (Path(sys.argv[1]) / "phase.csv").open() as f:
    rows = {
        (int(r["shift"]), r["lane"]): r
        for r in csv.DictReader(f)
        if r["case"] == "adaptive"
    }
assert len(rows) == 120
data = [
    [
        [
            float(rows[i, lane][k])
            for k in ("det_kg", "delivery_kg", "peak_pa", "first_min", "second_min")
        ]
        for lane in ("outlet", "span")
    ]
    for i in range(60)
]
print(
    """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>S4 · The hour boundary on 1641</title>
<style>
*{box-sizing:border-box}body{background:#f3f5f2;color:#1b3334;font:16px/1.5 system-ui;margin:0}
main{max-width:860px;margin:auto;padding:4vw 16px}h1{line-height:1.2;font-size:clamp(1.8rem,5vw,2.5rem);margin:10px 0}
header,output{font-weight:700;color:#21655c}header{font-size:.82rem;letter-spacing:.09em}
section{background:white;border:1px solid #d0deda;border-radius:12px;padding:20px;overflow:auto}
svg,input,table{width:100%}input{accent-color:#115e55;margin:16px 0}svg{font-size:15px}
table{border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;border-bottom:1px solid #d0deda;padding:8px 4px}
tr>:first-child{text-align:left}tr>:nth-child(2){color:#964617}tr>:last-child{color:#116259;font-weight:650}
small{display:block;margin-top:14px;color:#466064}
</style><main><header>WEPP FOREST RS &nbsp; / &nbsp; S4 &nbsp; / &nbsp; HILL 1641</header>
<h1>One storm, 60 start times</h1>
<p>Moving a short pulse across an hour changed the sediment calculation. Following the same flow across both hours recovered the one-minute result for all 60 placements.</p>
<section><strong>OFE 2 detachment in kg</strong>
<svg viewBox="0 0 720 205" role="img" aria-label="S3 drops from 68.85 to 18.34 kg near the hour boundary. S4 holds 68.85 kg throughout.">
<path d="M40 20V165H700" fill="none" stroke="#97a9a6"/>
<text x="12" y="169">0</text><text x="9" y="32">70</text>
<text x="40" y="190">0</text><text x="360" y="190" text-anchor="middle">Shift in minutes</text><text x="680" y="190">59</text>
<path id="old" fill="none" stroke="#b95e22" stroke-width="5"/>
<path id="new" fill="none" stroke="#116259" stroke-width="3" stroke-dasharray="8 4"/>
<line id="cursor" stroke="#495965" y1="12" y2="165"/>
<circle id="s3" r="6" fill="#b95e22"/><circle id="s4" r="5" fill="#116259"/></svg>
<label for="shift">Shift the storm by <output id="minutes" for="shift"></output></label>
<input type="range" min="0" max="59" value="45" id="shift">
<table><thead><tr><th>OFE 2</th><th>S3</th><th>S4</th></tr></thead><tbody id="results"></tbody></table>
<small>The receiving OFE deposited the entire load. Outlet export was zero throughout. Steps refer to the two consecutive hours around the join.</small></section>
<p>Fixed inputs from 0008/130, first hour. Each placement also ran across midnight with the same sediment result. This is a timing experiment with frozen soil and geometry.</p></main>
<script>
const data = """
    + json.dumps(data, separators=(",", ":"))
    + """;
const el=id=>document.getElementById(id), x=i=>40+660*i/59, y=v=>165-2*v;
['old','new'].forEach((id,j)=>el(id).setAttribute('d','M'+data.map((p,i)=>x(i)+','+y(p[j][0])).join('L')));
function update(){
 const i=+el('shift').value, p=data[i];
 el('minutes').value=i+' min';
 ['x1','x2'].forEach(k=>el('cursor').setAttribute(k,x(i)));
 ['s3','s4'].forEach((id,j)=>{el(id).setAttribute('cx',x(i));el(id).setAttribute('cy',y(p[j][0]))});
 el('results').innerHTML=['Detachment, kg','To OFE 3, kg','Peak shear, Pa','First step, min','Second step, min'].map((k,r)=>
 '<tr><th scope="row">'+k+'</th>'+p.map(v=>'<td>'+v[r].toFixed(r<3?2:0)+'</td>').join('')+'</tr>').join('');
}
el('shift').oninput=update;update();
</script></html>"""
)
