"""Pair flux totals, mean stocks and changes in storage over identical windows."""

import numpy as np
import pandas as pd
from compare import ROOT, models, output, save

controls, events = output(models[0])
time = controls.index
windows = {}
windows["Calendar year"] = [
    (pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31)) for y in range(1982, 2004)
]
for name, m1, m2 in [
    ("Oct–Mar", 10, 3),
    ("Apr–Sep", 4, 9),
    ("October", 10, 10),
    ("November", 11, 11),
    ("Mar–May", 3, 5),
    ("Jul–Sep", 7, 9),
]:
    windows[name] = [
        (
            pd.Timestamp(y - int(m1 > m2), m1, 1),
            pd.Timestamp(y, m2, 1) + pd.offsets.MonthEnd(0),
        )
        for y in range(1983, 2003)
    ]
windows["Autumn floods"] = [
    (pd.Timestamp(r.first), pd.Timestamp(r.last))
    for r in events[events.autumn].itertuples()
]
low = pd.read_csv(ROOT / "10_1/T-low.csv", parse_dates=["last"])
windows["Summer low weeks"] = [(e - pd.Timedelta(days=6), e) for e in low["last"]]
flow = [
    "P",
    "liquid",
    "surface",
    "lateral",
    "recharge",
    "ET",
    "plant",
    "soil_evap",
    "interception_evap",
    "base",
    "spill",
    "seep",
    "bed",
    "routing",
    "gauge",
]
stocks = ["store", "remaining", "swe", "ice", "interception", "groundwater"]
measure = (
    flow
    + stocks
    + [
        "hydro",
        "soil_change",
        "swe_change",
        "gw_change",
        "interception_change",
        "start_space",
        "end_space",
    ]
)
out = []
for m in models:
    d, _ = output(m)
    assert d.index.equals(time)
    np.testing.assert_allclose(
        d.ET, d.plant + d.soil_evap + d.interception_evap, atol=1e-9
    )
    assert pd.read_csv(ROOT / m / "T-low.csv", parse_dates=["last"])["last"].equals(
        low["last"]
    )
    for group, pairs in windows.items():
        for a, b in pairs:
            span = d.loc[a:b]
            start = d.loc[a - pd.Timedelta(days=1)]
            last = d.loc[b]
            assert group == "Calendar year" or span.use.all()
            values = dict(**span[flow].sum().to_dict(), **span[stocks].mean().to_dict())
            for name, col in [
                ("soil", "store"),
                ("swe", "swe"),
                ("gw", "groundwater"),
                ("interception", "interception"),
            ]:
                values[name + "_change"] = last[col] - start[col]
            values.update(
                hydro=values["surface"] + values["lateral"],
                start_space=start.remaining,
                end_space=last.remaining,
            )
            np.testing.assert_allclose(
                values["gw_change"],
                values["recharge"]
                + values["bed"]
                - values["base"]
                - values["seep"]
                - values["spill"],
                atol=1e-7,
            )
            np.testing.assert_allclose(
                values["gauge"],
                values["hydro"] + values["routing"] + values["base"] + values["spill"],
                atol=1e-7,
            )
            out.append(
                dict(
                    model=m,
                    period=group,
                    first=a.date(),
                    last=b.date(),
                    days=len(span),
                    **values,
                )
            )
frame = pd.DataFrame(out)
save(frame, "process_windows")
rows = []
for group, w in frame.groupby("period", sort=False):
    for v in measure:
        ts = w.pivot(index="last", columns="model", values=v)[models]
        assert ts.notna().all().all()
        rec = dict(period=group, term=v, n=len(ts), **ts.mean().to_dict())
        for m in models[1:]:
            delta = ts[m] - ts["10_1"]
            rec["delta_" + m] = delta.mean()
            rec["min_" + m] = delta.min()
            rec["max_" + m] = delta.max()
        rows.append(rec)
save(rows, "effects")
for p in ["Calendar year", "Jul–Sep", "Summer low weeks", "Autumn floods"]:
    print(p)
    print(
        pd.DataFrame(rows)
        .query("period==@p")[
            ["term", "10_1", "30_1", "30_3", "delta_30_1", "delta_30_3"]
        ]
        .round(4)
        .to_string(index=False)
    )
