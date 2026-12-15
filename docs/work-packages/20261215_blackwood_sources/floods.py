"""Area-weight the daily single-OFE hillslope diagnostics across the entire basin."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay import ALL, PHASE

work, calibration = map(Path, sys.argv[1:])
dates = pd.date_range("1980-01-01", "1992-12-31")
events = pd.read_csv(work / "report/events.csv", parse_dates=["start", "end"])
obs = pd.read_csv(calibration / "inputs.csv", parse_dates=["date"], index_col="date")
columns = [
    "precipitation_mm",
    "liquid_input_mm",
    "snow_water_mm",
    "runoff_mm",
    "lateral_flow_mm",
    "deep_percolation_mm",
    "soil_water_total_mm",
]


def hill(h):
    slope = (folder / f"runs/p{h}.slp").read_text().splitlines()
    area = float(slope[2].split()[1]) * float(slope[3].split()[1])
    d = pd.read_csv(folder / f"{h}.csv")
    assert d.ofe.eq(1).all()
    np.testing.assert_array_equal(d.simulation_year + 1979, dates.year)
    np.testing.assert_array_equal(d.julian_day, dates.dayofyear)
    return area, area * d[columns].values


rows, days, scores = [], [], []
for case in ["control", *PHASE]:
    folder = work / case
    area = 0.0
    sums = np.zeros((len(dates), len(columns)))
    with ThreadPoolExecutor(6) as pool:
        for size, data in pool.map(hill, ALL):
            area += size
            sums += data
    basin = pd.DataFrame(sums / area, columns=columns, index=dates)
    outlet = pd.read_csv(folder / "routed/water_events.csv")
    basin["obs_m3"] = obs.obs_m3
    basin["sim_m3"] = outlet.volume_m3.to_numpy()
    basin["obs_kg"] = obs.obs_kg
    basin["sim_kg"] = outlet.outlet_sediment_kg.to_numpy()
    for period, sl in [("fit", slice("1982", "1985")), ("test", slice("1986", "1992-09-29"))]:
        d = basin.loc[sl]
        assert d.notna().all().all()
        bias = d.sim_m3.sum() / d.obs_m3.sum()
        spread = d.sim_m3.std() / d.obs_m3.std()
        r = d.sim_m3.corr(d.obs_m3)
        nse = 1 - ((d.sim_m3 - d.obs_m3) ** 2).sum() / ((d.obs_m3 - d.obs_m3.mean()) ** 2).sum()
        scores.append(
            {
                "case": case,
                "period": period,
                "ratio": bias,
                "correlation": r,
                "nse": nse,
                "kge": 1 - np.linalg.norm([bias - 1, spread - 1, r - 1]),
            }
        )
    for w in events[(events.case == case) & events.event.isin([22, 23])].itertuples():
        d = basin.loc[w.start : w.end]
        before = basin.loc[w.start - pd.Timedelta(days=1)]
        row = {"case": case, "event": w.event, "area_m2": area}
        for key in columns:
            if key in ("snow_water_mm", "soil_water_total_mm"):
                row["opening_" + key] = before[key]
                row["change_" + key] = d.iloc[-1][key] - before[key]
            else:
                row[key] = d[key].sum()
        for label in ("obs", "sim"):
            vol = d[label + "_m3"]
            row[label + "_peak_day"] = vol.idxmax().date()
            row[label + "_peak_mean_m3_s"] = vol.max() / 86400
        rows.append(row)
        days.append(d.assign(case=case, event=w.event).rename_axis("date").reset_index())

for name, frame in [
    ("floods", pd.DataFrame(rows)),
    ("days", pd.concat(days)),
    ("flow", pd.DataFrame(scores)),
]:
    frame.to_csv(work / f"report/{name}.csv", index=False, float_format="%.12g")
