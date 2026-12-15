"""Compare matched native and Rust HBP histories and score the fixed event windows."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import CASES, PHASE, SITES

work, calibration = map(Path, sys.argv[1:])
report = work / "report"
report.mkdir(exist_ok=True)
obs = pd.read_csv(calibration / "inputs.csv", parse_dates=["date"], index_col="date")
windows = pd.read_csv(
    Path(__file__).resolve().parent.parent / "20261215_interval_channel/events.csv",
    parse_dates=["start", "end"],
)
dates = pd.date_range("1980-01-01", "1992-12-31")
assert dates.equals(obs.index)


def save(rows, name):
    pd.DataFrame(rows).to_csv(report / name, index=False, float_format="%.12g")


def compare(row, field, first, second, names):
    delta = second - first
    day = delta.abs().idxmax()
    row[field + "_max_date"] = day.date()
    for label, series in zip(names, [first, second]):
        row[label + "_" + field] = series.sum()
        row[label + "_on_max_" + field] = series.loc[day]


def read_hbp(path):
    proc = subprocess.run([calibration / "check", path], capture_output=True, check=True)
    df = pd.read_csv(io.BytesIO(proc.stdout))
    assert df.hill.eq(h).all()
    df.index = pd.to_datetime(df.year.astype(str) + df.j.astype(str).str.zfill(3), format="%Y%j")
    assert df.index.is_unique and df.index.isin(dates).all()
    return df[["water", "sediment"]].reindex(dates, fill_value=0)


parity = []
for case, sites in CASES.items():
    if case in PHASE:
        continue
    for h in sorted(set(sites).intersection(SITES)):
        name = f"output/H{h}.hbp"
        rust = read_hbp(work / case / name)
        forest = read_hbp(work / "native" / case / str(h) / name)
        row = {"case": case, "hill": h}
        for var, unit in [("water", "m3"), ("sediment", "kg")]:
            compare(row, unit, forest[var], rust[var], ("forest", "rust"))
            if h == 535 and case == "floor":
                for label, series in [("forest", forest), ("rust", rust)]:
                    row[label + "_1989_294_" + unit] = series.loc["1989-10-21", var]
        parity.append(row)
save(parity, "native.csv")

events, totals = [], []
for case in CASES:
    path = work / case / "routed/water_events.csv"
    d = pd.read_csv(path, float_precision="round_trip")
    assert d.element.eq(892).all() and np.isfinite(d.values).all()
    np.testing.assert_array_equal(d.year, dates.year)
    np.testing.assert_array_equal(d.day, dates.dayofyear)
    d.index = dates
    if case == "control":
        base = d
        assert (
            path.read_bytes()
            == (calibration / "widths/k1_s19/routed/water_events.csv").read_bytes()
        )
    row = {"case": case}
    for var, unit in [("volume_m3", "m3"), ("outlet_sediment_kg", "kg")]:
        compare(row, unit, base[var], d[var], ("control", "case"))
    for w in windows.itertuples():
        sl = d.loc[w.start : w.end]
        events.append(
            {
                "case": case,
                "event": w.event,
                "period": w.period,
                "start": w.start.date(),
                "end": w.end.date(),
                "obs_m3": w.obs_m3,
                "sim_m3": sl.volume_m3.sum(),
                "obs_kg": w.obs_kg,
                "sim_kg": sl.outlet_sediment_kg.sum(),
                "ratio": sl.outlet_sediment_kg.sum() / w.obs_kg,
            }
        )
    scores = pd.DataFrame(events[-len(windows) :])
    for period in ["fit", "test"]:
        s = scores[scores.period == period]
        for key, value in {
            "hits": s.ratio.between(0.5, 1.5).sum(),
            "low": (s.ratio < 0.5).sum(),
            "high": (s.ratio > 1.5).sum(),
            "event_kg": s.sim_kg.sum(),
        }.items():
            row[period + "_" + key] = value
    test = d.loc["1986":"1992-09-29"]
    row["test_all_kg"] = test.outlet_sediment_kg.sum()
    row["test_all_m3"] = test.volume_m3.sum()
    row["oct25_1991_kg"] = d.loc["1991-10-25", "outlet_sediment_kg"]
    totals.append(row)
save(events, "events.csv")
save(totals, "outlet.csv")

# Compare the storm entering the largest daily HBP differences.
storm = []
for case in ["control", "floor", "no_adjust"]:
    h = 535
    path = work / "native" / case / str(h) / "output/H535.element.dat"
    native = pd.read_csv(path, sep=r"\s+", skiprows=[1])
    rust = pd.read_parquet(work / case / "535/interchange/H.element.parquet")
    for day in [25, 26]:
        pair = [
            ("forest", native.query("OFE == 1 and YYYY == 12 and MM == 10 and DD == @day")),
            (
                "rust",
                rust.query("ofe_id == 1 and year == 1991 and month == 10 and day_of_month == @day"),
            ),
        ]
        for model, element in pair:
            assert len(element) <= 1
            fields = ["Precip", "Runoff", "PeakRO", "EffDur", "Keff", "Sm", "RilCov", "SedLeave"]
            storm.append(
                dict(
                    case=case,
                    model=model,
                    day=day,
                    **(element.iloc[0][fields].to_dict() if len(element) else {}),
                )
            )
save(storm, "storm.csv")
