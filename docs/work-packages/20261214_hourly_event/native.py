"""Compare native WAT and ELEMENT against continuous Rust by physical date."""

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from replay_local import CASES

root = Path(sys.argv[1])
rows = []
for name, hill, start, years, n, extras, digest in CASES:
    folder = root / name
    assert (
        "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
        in (folder / "native.log").read_text()
    )
    data = pd.read_csv(folder / "after.csv")
    data["year"] = data.simulation_year + start - 1
    keys = ["year", "julian_day", "ofe"]
    x = data.set_index(keys, verify_integrity=True)
    ford = {}
    for line in (folder / f"output/H{hill}.wat.dat").read_text().splitlines():
        r = line.split()
        if not r or not r[0].isdigit():
            continue
        o, j, y = map(int, r[:3])
        ford[y, j, o] = [float(r[5]), 0.0, 0.0]
    assert set(x.index) == set(ford), name
    seen = set()
    for line in (folder / f"output/H{hill}.element.dat").read_text().splitlines():
        r = line.split()
        if not r or not r[0].isdigit():
            continue
        o, d, m, y = map(int, r[:4])
        y += start - 1
        k = (y, date(y, m, d).timetuple().tm_yday, o)
        assert k not in seen
        seen.add(k)
        ford[k][1:] = [float(r[7]), float(r[23])]
    fields = ["runoff_mm", "peak_mm_h", "sed_leave_kg_m"]
    f = pd.DataFrame.from_dict(ford, orient="index", columns=fields).reindex(x.index)
    assert np.isfinite(f.to_numpy()).all()
    for field in fields:
        delta = x[field] - f[field]
        k = delta.abs().idxmax()
        flow = field != "peak_mm_h"
        outlet = x.index.get_level_values("ofe") == n
        rows.append(
            {
                "project": name,
                "hill": hill,
                "years": len(x.index.get_level_values("year").unique()),
                "ofes": n,
                "field": field,
                "year": k[0],
                "julian": k[1],
                "ofe": k[2],
                "forest": f.at[k, field],
                "hourly": x.at[k, field],
                "forest_outlet_total": f[field][outlet].sum() if flow else None,
                "hourly_outlet_total": x[field][outlet].sum() if flow else None,
            }
        )
out = pd.DataFrame(rows)
out.to_csv(root / "native.csv", index=False, float_format="%.12g")
print(
    out.loc[(out.hourly - out.forest).abs().groupby(out.field).idxmax()].to_string(
        index=False
    )
)
