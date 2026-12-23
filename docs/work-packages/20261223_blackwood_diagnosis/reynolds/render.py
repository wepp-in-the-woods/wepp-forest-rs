"""Render a single-file H1 comparison from the verified tables."""

import csv
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
folder = Path(sys.argv[1])
base = (
    (here.parents[1] / "20261222_s8_blackwood/calibration/viewer.html")
    .read_text()
    .split("<main>")[0]
)
base = base.replace("Streamflow calibration", "Reynolds transition").replace(
    "Blackwood Creek · USGS 10336660", "Blackwood Creek · Surface hydraulics"
)
base = base.replace(
    "</head>",
    '<meta name="wepp-study" content="Rust 6fd8b4e6 · Experimental openWEPP ce22bcd2 resistance · H1 OFE 2, January 1, 1997">\n</head>',
)
template = (here / "viewer.html").read_text()


def data(name):
    with (folder / name).open() as f:
        return list(csv.DictReader(f))


sweep = [[float(v) for v in r.values()] for r in data("sweep.csv")]
limits = [float(r["lower_m"]) * 1000 for r in data("bounds.csv")]
report = base.replace(
    "</style>",
    """
main{max-width:1280px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:22px}
.pair svg{height:284px}.pair h2{font-size:15px}.key{margin:8px 0 13px}
input{width:min(45vw,440px);accent-color:#07725c}output{font-weight:650}
#status{font-weight:650;color:#145745}.pair>div{min-width:0}
@media(max-width:850px){.pair{grid-template-columns:1fr}}
</style>""",
) + template.replace("/*SWEEP*/", json.dumps(sweep, separators=(",", ":"))).replace(
    "/*LIMITS*/", json.dumps(limits)
)
(folder / "reynolds.html").write_text(report)
