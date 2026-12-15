import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

d = pd.DataFrame(
    f["properties"] for f in json.loads(Path("daily.json").read_text())["features"]
)
assert (
    d.approval_status.eq("Approved").all()
    and d.unit_of_measure.eq("ft^3/s").all()
    and d.monitoring_location_id.eq("USGS-10336660").all()
    and d.parameter_code.eq("00060").all()
)
d.index = pd.to_datetime(d.time)
d = d.sort_index()
assert d.index.equals(pd.date_range("1990-01-01", "2016-12-31"))
t = pd.DataFrame(
    {
        "obs": d.value.astype(float) * 0.3048**3,
        "estimated": d.qualifier.astype(str).str.contains("ESTIMATED"),
    }
)
for key, folder in zip(
    ["jul20", "aug20", "sep20", "oct20", "dec20", "dec22"],
    Path("archives").read_text().splitlines(),
    strict=True,
):
    p = Path("refs") / folder / "wepp/output/chanwb.out"
    a = np.loadtxt(p, skiprows=11)
    i = pd.date_range("1990-01-01", periods=len(a))
    assert np.array_equal(i.year, a[:, 0]) and np.array_equal(i.dayofyear, a[:, 1])
    print(
        key,
        hashlib.sha256(p.read_bytes()).hexdigest(),
        "elm",
        np.unique(a[:, 2]),
        "min max volume_m3",
        a[:, 5].min(),
        a[:, 5].max(),
    )
    t[key] = pd.Series(a[:, 5] / 86400, index=i)
    if key == "jul20":
        e = np.loadtxt(p.parent / "ebe_pw0.txt", skiprows=9, usecols=[0, 1, 2, 4, 5, 6])
        assert (
            np.array_equal(i.day, e[:, 0])
            and np.array_equal(i.month, e[:, 1])
            and np.array_equal(i.year, e[:, 2] + 1989)
        )
        assert np.array_equal(e[:, 3], a[:, 5])
        print("max discrepancy", abs(e[:, 3] - a[:, 5]).max())
        t["jul20_sed"] = e[:, 5]
old = pd.read_csv(sys.argv[1] + "/daily.csv", index_col=0, parse_dates=[0]).loc["1990":]
print("max gauge diff", abs(t.obs.loc[:"1992"] - old.obs_q).max())
assert np.allclose(t.obs.loc[:"1992"], old.obs_q)
for k in ["control", "k75", "k65", "rock25", "k65M1"]:
    p = Path("long") / k / "routed/water_events.csv"
    if (
        p.exists()
        and len(p.read_text().splitlines())
        == len(pd.date_range("1980-01-01", "2016-12-31")) + 1
    ):
        r = pd.read_csv(p)
        r.index = pd.date_range("1980-01-01", periods=len(r))
        assert (
            np.array_equal(r.index.year, r.year)
            and np.array_equal(r.index.dayofyear, r.day)
            and r.element.eq(892).all()
        )
        assert np.isfinite(r.values).all() and (r.values >= 0).all().all()
        assert np.allclose(
            r.loc[:"1992"].volume_m3 / 86400,
            pd.read_csv(sys.argv[1] + "/daily.csv")[k + "_q"],
            rtol=1e-10,
            atol=0,
        )
        t[k] = r.volume_m3 / 86400
    else:
        raise ValueError(f"Missing or incomplete routing series {p}")
t.to_csv("combined.csv", index_label="date")
