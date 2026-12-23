"""Check the proposed continuous lateral-K profile against mapped columns and two histories."""

import shlex
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import HERE

sys.path.insert(0, str(HERE.parent))
from study import DATES, EVENT, ND, calendar, write

sys.path.insert(0, str(HERE.parents[1] / "spring"))
from extract import COLUMNS, read

archive, work, dest = map(Path, sys.argv[1:])
base = archive / "P25/full/distributed"
counts = [
    len(shlex.split(line))
    for h in range(1, 602)
    for line in (base / f"runs/p{h}.sol").read_text().splitlines()
    if line.lstrip().startswith("'")
]
assert counts == [8] * 2335  # no independent avke in any OFE header
m = pd.read_csv(archive / "drainage/mapped.csv").query("model=='D'").copy()
g = m.groupby(["hill", "ofe"])
m["a"] = g.depth_m.shift(1, fill_value=0)
m["dz"] = m.depth_m - m.a
m["v"] = m.vertical * 3.6e6
m["h"] = m.k * 3.6e6
m["surface"] = g.v.transform("first")
m["deep"] = g.v.transform("last")
length_m = 0.2
m["trial"] = m.deep + (25 * m.surface - m.deep) * length_m / m.dz * (
    np.exp(-m.a / length_m) - np.exp(-m.depth_m / length_m)
)
m["old_T"] = m.h * m.dz
m["new_T"] = m.trial * m.dz
a = pd.read_csv(dest / "inputs.csv").set_index(["hill", "ofe"])
a["surface"] = g.surface.first()
a["deep"] = g.deep.last()
a["old_T"] = g.old_T.sum()
a["new_T"] = g.new_T.sum()
# Closed form over the entire column independently checks layer averaging.
depth = g.depth_m.max()
np.testing.assert_allclose(
    a.new_T,
    a.deep * depth
    + (25 * a.surface - a.deep) * length_m * (1 - np.exp(-depth / length_m)),
)
assert (a.old_T > 0).all()
a["increase"] = a.new_T > a.old_T
a["rising_profile"] = a.deep > 25 * a.surface
a["shallow"] = a.input_mm == 400
summary = (
    a.groupby(["shallow", "increase", "rising_profile"])
    .area_m2.agg(ofes="size", area_m2="sum")
    .reset_index()
)
summary["area_pct"] = 100 * summary.area_m2 / a.area_m2.sum()
write(summary, dest, "curve-area")
sample = m[m.hill.isin([417, 572])]
write(
    sample[["hill", "ofe", "layer", "depth_m", "v", "h", "trial"]], dest, "curve-layers"
)
cal, _ = calendar(archive)
days = DATES[DATES.year >= 1982]
windows = {
    "all": days,
    "outside": ND[~cal.obs20],
    "peak": ND[cal.obs20],
    "Apr-Jul": days[days.month.isin([4, 5, 6, 7])],
    "event": EVENT,
    "Nov8": EVENT[2:3],
    "following21": pd.date_range(EVENT[-1] + pd.Timedelta(days=1), periods=21),
    "May19": pd.DatetimeIndex(["2005-05-19"]),
}
rows = []
for h in [417, 572]:
    trace = (work / f"curve/{h}.log").read_text().splitlines()
    layers = np.array(
        [[float(x) for x in s.split(",")[1:]] for s in trace if s.startswith("CURVE,")]
    )
    part = sample[sample.hill == h]
    np.testing.assert_allclose(
        layers[:, 2:] * 3.6e6, part[["v", "trial"]], rtol=5 * np.finfo("f4").eps
    )
    for mode, folder in [("reference", base), ("curve", work / "curve")]:
        data, area = read(folder, h, "s7")
        frame = pd.DataFrame(data, index=DATES, columns=COLUMNS)
        assert np.isfinite(data).all()
        if mode == "reference":
            original = frame
        else:
            np.testing.assert_array_equal(frame.precip, original.precip)
        frame["delivery"] = frame.surface + frame.lateral + frame.tile + frame.base
        frame["stock_change"] = frame.soil.diff()
        for name, window in windows.items():
            f = frame.loc[window]
            delta = f.delivery - original.delivery.loc[window]
            day = delta.abs().idxmax()
            rows.append(
                dict(
                    hill=h,
                    mode=mode,
                    period=name,
                    largest_date=day.date(),
                    largest_change_m3=delta.at[day],
                    **f[
                        [
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "et",
                            "deep",
                            "stock_change",
                        ]
                    ].sum(),
                )
            )
write(pd.DataFrame(rows), dest, "curve-flows")
