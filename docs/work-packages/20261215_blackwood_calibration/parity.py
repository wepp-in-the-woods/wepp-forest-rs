"""Compare independent Forest and Rust outputs by date and element."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(sys.argv[1])
out = work / "report"
events = pd.read_csv(out / "daily_events.csv", parse_dates=["start", "end"])
summary, scores = [], []
for trial in ["k1_s19", *(work / "daily_selection.txt").read_text().splitlines()]:
    path = work / "native" / trial
    assert b"COMPLETED WATERSHED SIMULATION SUCCESSFULLY" in (path / "log").read_bytes()
    raw = pd.read_csv(path / "output/ebe_pw0.txt", sep=r"\s+", skiprows=9, header=None)
    assert raw[10].eq(892).all()
    raw.index = pd.to_datetime({"day": raw[0], "month": raw[1], "year": raw[2] + 1979})
    dates = pd.date_range("1980", "1992-12-31")
    assert raw.index.equals(dates)
    rust = pd.read_csv(
        work / "daily" / trial / "routed/water_events.csv", float_precision="round_trip"
    )
    assert rust.element.eq(892).all()
    np.testing.assert_array_equal(rust.year, dates.year)
    np.testing.assert_array_equal(rust.day, dates.dayofyear)
    rust.index = dates
    for key, column in [("outlet_sediment_kg", 6), ("volume_m3", 4), ("peak_m3_s", 5)]:
        native = raw[column]
        assert np.isfinite(native).all() and (native >= 0).all()
        delta = rust[key] - native
        i = delta.abs().idxmax()
        summary.append(
            {
                "trial": trial,
                "quantity": key,
                "date": i.date(),
                "forest": native[i],
                "rust": rust[key][i],
                "delta": delta[i],
                "forest_total": native.sum() if column != 5 else None,
                "rust_total": rust[key].sum() if column != 5 else None,
            }
        )
    for e in events[events.trial == trial].itertuples():
        kg = raw.loc[e.start : e.end, 6].sum()
        hit = 0.5 <= kg / e.obs_kg <= 1.5
        scores.append(
            {
                "trial": trial,
                "period": e.period,
                "event": e.event,
                "start": e.start.date(),
                "end": e.end.date(),
                "forest_kg": kg,
                "rust_kg": e.sim_kg,
                "obs_kg": e.obs_kg,
                "forest_hit": hit,
                "rust_hit": e.hit,
            }
        )
for key, rows in [("parity", summary), ("parity_events", scores)]:
    pd.DataFrame(rows).to_csv(out / f"{key}.csv", index=False, float_format="%.12g")
print("Changed classifications", sum(r["forest_hit"] != r["rust_hit"] for r in scores))
