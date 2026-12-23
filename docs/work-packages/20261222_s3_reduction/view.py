"""Build a standalone, offline S3 results page from the verified CSVs."""

import csv
import sys
from pathlib import Path

RULES = {
    "fixed5": "Fixed 5 min",
    "fixed1": "Fixed 1 min",
    "forcing": "Forcing",
    "edges": "Edges",
    "pulse": "Pulse",
    "outlet": "Outlet",
}
PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wave-1 interval comparison · S3</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f2;color:#1b3334;font:16px/1.45 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:28px 18px}
header{font-weight:700;letter-spacing:.1em;font-size:.8rem;color:#21655c}h1,h2,p{margin:.35em 0}h1{font-size:clamp(1.7rem,4vw,2.5rem)}h2{font-size:1.2rem}
section{background:white;padding:18px 22px;margin:20px 0;border:1px solid #d6dfde;border-radius:12px}
.bar{display:grid;grid-template-columns:105px 1fr 100px;align-items:center;gap:10px;font-size:.94rem;margin-top:7px;font-variant-numeric:tabular-nums}
.track{background:#edf1ee;border-radius:3px}i{display:block;background:#617785;height:11px;border-radius:3px}
b{text-align:right}small{color:#466064;display:block;margin-top:10px}label{cursor:pointer;display:inline-block;border:1px solid #c1cfcb;border-radius:6px;padding:6px 13px;margin:8px 6px 8px 0}
input{position:absolute;opacity:0}input:focus-visible+label{outline:3px solid #9c6213;outline-offset:2px}
input:checked+label{background:#115e55;color:white}article{display:none;overflow:auto}
table{border-collapse:collapse;width:100%;font-size:.91rem;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:.55em;border-bottom:1px solid #dfe6e4;white-space:nowrap}
thead th{font-size:.83rem;color:#435e61}tr>:first-child{text-align:left}.outlet{color:#08594c;font-weight:700}.outlet i{background:#117568}tr.outlet{background:#e5f5ed}.fixed5 i{background:#a35f22}
@media(max-width:600px){section{padding:12px}main{padding:18px 8px}.bar{grid-template-columns:92px 1fr 79px;font-size:.86rem}}
"""


def generate(root):
    def data(file):
        with (root / (file + ".csv")).open() as f:
            return list(csv.DictReader(f))

    counts = {(x["id"], x["rule"]): int(x["solves"]) for x in data("checks")}
    hills = list(dict.fromkeys(i for i, _ in counts))
    if len(hills) != 8:
        raise ValueError("Expected all eight S3 histories")
    periods = {
        (x["id"], x["rule"]): x for x in data("periods") if x["window"] == "history"
    }
    decks = data("ofes")
    rules = {r: sum(counts[i, r] for i in hills) for r in RULES}
    page = PAGE + "".join(f"#d{i}:checked~#p{i}{{display:block}}" for i in hills)
    page += """</style><main>
    <header>WEPP FOREST RS &nbsp; / &nbsp; S3 &nbsp; / &nbsp; 22 DEC 2026</header>
    <h1>Wave-1 interval comparison</h1>
    <p>Each rule uses the same distributed water. The outlet rule keeps five minutes or finer whenever direct flow reaches the hill outlet.</p>
    <section><h2>Active solves across eight histories</h2>"""
    for r, label in RULES.items():
        page += f'<div class="bar {r}"><span>{label}</span><div class="track"><i style="width:{100 * rules[r] / max(rules.values()):.4f}%"></i></div><b>{rules[r]:,}</b></div>'
    page += f"""<small>The outlet rule reduces the five-minute count by {1 - rules["outlet"] / rules["fixed5"]:.1%}. Counts exclude station retries. Runtime remains unmeasured.</small></section>
    <section><h2>Choose a deck</h2>"""
    for j, i in enumerate(hills):
        page += f'<input id="d{i}" type="radio" name="hill" aria-controls="p{i}" {"checked" if j == 0 else ""}><label for="d{i}">{i}</label>'
    for i in hills:
        q = periods[i, "fixed5"]
        page += f'<article id="p{i}"><h2>Deck {i} &nbsp;·&nbsp; {q["first"]} – {q["last"]}</h2>'
        page += "<table><thead><tr><th>Rule</th><th>Solves</th><th>Export<br>kg</th><th>Recession<br>kg</th><th>Hourly peak<br>kg/h</th><th>Peak hour<br>year/day/hour</th><th>5 min peak<br>kg/h</th></tr></thead><tbody>"
        for r, label in RULES.items():
            q = periods[i, r]
            page += (
                f'<tr class="{r}"><th scope="row">{label}</th><td>{counts[i, r]:,}</td>'
            )
            for k in ["wave_kg", "wave_recession_kg", "wave_peak_kg_h"]:
                page += f"<td>{float(q[k]):,.7g}</td>"
            peak = (
                f"{float(q['resolved_5min_peak_kg_h']):,.7g}"
                if q["peak_confirmed"] == "True"
                else "Unresolved"
            )
            page += f"<td>{q['wave_peak_at'] or '—'}</td><td>{peak}</td></tr>"
        page += "</tbody></table>"
        if i == "1143":
            selected = periods[i, "outlet"]
            base = periods[i, "fixed5"]

            difference = {
                field: float(selected[field]) - float(base[field])
                for field in ("wave_kg", "wave_det_kg", "wave_dep_kg")
            }

            page += (
                "<p>Compared with fixed five minutes, the outlet rule changed "
                f"export by {difference['wave_kg']:+.3f} kg, gross detachment by "
                f"{difference['wave_det_kg']:+.3f} kg and deposition by "
                f"{difference['wave_dep_kg']:+.3f} kg over six years.</p>"
            )
        if i == "1641":
            page += "<p>OFE 3 retained all sediment. Detachment on OFE 2 still changed during a six-minute pulse.</p>"
            for x in decks:
                if (
                    x["id"] == i
                    and x["ofe"] == "2"
                    and x["rule"] in ("fixed5", "fixed1", "outlet")
                ):
                    page += f"<strong>{RULES[x['rule']]}</strong> {float(x['det_kg']):.2f} kg &nbsp; "
        page += "</article>"
    return (
        page
        + """<small>Hours run from 1 to 24. Recession includes declining positive direct flow without local rain or excess. A five-minute peak is unresolved if an hourly interval could contain a larger pulse.</small></section>
    <h2>How the clock works</h2>
    <p><strong>Forcing</strong> uses five minutes for liquid input or excess and an hour otherwise. <strong>Edges</strong> adds one minute when direct flow starts or stops within an hour.</p>
    <p><strong>Pulse</strong> reserves one minute for flow bounded by dry minutes within an hour. It keeps five minutes on other edges. <strong>Outlet</strong> adds the direct outlet flow check to Pulse. A pulse crossing an hour boundary can still receive five-minute treatment.</p>
    <small>Manual experiment on archived hillslopes. Production still uses transient sediment.</small></main></html>
"""
    )


if __name__ == "__main__":
    print(generate(Path(sys.argv[1])), end="")
