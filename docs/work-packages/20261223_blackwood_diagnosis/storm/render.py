"""Assemble the offline S9 storm timing comparison."""

import sys
from pathlib import Path

from schedule import here, old

folder = Path(sys.argv[1])
base = (old / "viewer.html").read_text().split("<main>")[0]
style = """
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.grid h2{font-size:15px;margin:10px 0 0}.grid svg{height:300px}
.read{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.read b{min-width:auto}.read strong{font-weight:600}
.key{margin-top:6px}#rows tr:nth-child(2),#rows tr:nth-child(5){border-top:2px solid #b1c7cc}
#overview tr:last-child{font-weight:650;border-top:2px solid #b1c7cc}
#overA,#overB{text-align:center}
#overview td:nth-child(2),#overview td:nth-child(5),#overA,#overB{border-left:1px solid var(--rule)}
#rows td,#rows th{padding-left:6px;padding-right:6px}
#budget tr:last-child td{padding-bottom:14px}
@media(max-width:800px){.grid{grid-template-columns:minmax(0,1fr);gap:5px}}
"""
shell = base.replace("Streamflow calibration", "S9 storm timing").replace(
    "</style>", style + "</style>"
)
shell = shell.replace(
    "</head>",
    '<meta name="wepp-study" content="Rust 41cb7ccf · Experimental storm schedules and routing · Calibrated R25, five floods in 1997–2021">\n</head>',
)
view = (here / "viewer.html").read_text()
(folder / "storm.html").write_text(
    shell + view.replace("/*DATA*/", (folder / "series.json").read_text())
)
