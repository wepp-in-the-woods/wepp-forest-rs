"""Compare the archived project lookup to the actual C specialization."""

import csv
import json
import os
from collections import Counter
from pathlib import Path

from hills import sha

x = Path(os.environ["X"])
original = Path(
    "/wc1/runs/wa/warming-championship/disturbed/disturbed_land_soil_lookup.csv"
)
current = (
    Path(os.environ["L"])
    / "candidate/wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv"
)


def read(p):
    with p.open() as handle:
        return {
            (r["luse"], r["stext"]): tuple(
                float(r[k]) if r[k] else None for k in ("ki", "kr", "shcrit", "avke")
            )
            for r in csv.DictReader(handle)
        }


old, new = map(read, [original, current])
names = ("interrill_erodibility_kg_s_m4", "rill_erodibility_s_m", "critical_shear_pa")
counts = Counter()
for i in range(1, 865):
    d = json.loads((x / "D0" / str(i) / "D0.yaml").read_bytes())["ofes"]
    c = json.loads((x / "C" / str(i) / f"p{i}.soil.yaml").read_bytes())["ofes"]
    for prev, item in zip(d, c, strict=True):
        s = item["specialization"]
        key = s["lookup"], s["texture"]
        assert tuple(s[k] for k in (*names, "surface_ksat_mm_h")) == new[key]
        before = tuple(prev["mineral"][k] for k in names)
        counts[key, before == old["forest", "all"][:3]] += 1
with (x / "lookup.csv").open("w") as handle:
    out = csv.writer(handle, lineterminator="\n")
    out.writerow(
        ["file", "lookup", "texture", "ki", "kr", "shcrit", "avke", "ofes", "sha256"]
    )
    out.writerow(
        [
            "archive",
            "forest",
            "all",
            *old["forest", "all"],
            sum(n for (_, match), n in counts.items() if match),
            sha(original),
        ]
    )
    for k in sorted({k for k, match in counts}):
        out.writerow(
            ["C", *k, *new[k], sum(counts[k, v] for v in [True, False]), sha(current)]
        )
