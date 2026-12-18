"""Compare production steps and time of concentration, and verify frozen deliveries."""

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from report import DATES, WINDOWS, largest

root = Path(sys.argv[1])
paths = list((root / "base/output").glob("H*.hbp"))
assert len(paths) == 625
for p in paths:
    with p.open("rb") as f:
        assert f.read(12) == b"WFPHBP01\x02\x00\x02\x00"
bins = root / "base/bins.csv.gz"
duckdb.execute("SET threads=1")
daily = duckdb.sql(f"""select year,day,sum(m3) as water,
    sum(k1),sum(k2),sum(k3),sum(k4),sum(k5) from '{bins}' group by year,day""").df()
calendar = pd.MultiIndex.from_arrays([DATES.year, DATES.dayofyear])
arrivals = daily.set_index(["year", "day"]).reindex(calendar, fill_value=0)
print("Decoded HBP totals", arrivals.sum().to_list())
ledger = pd.read_csv(
    root / "base/reports/bed_storage.csv", float_precision="round_trip"
)
reported = ledger[ledger.element == 0].local_hill_kg.to_numpy().reshape(-1, 5)
print("Largest daily class difference", largest(arrivals.values[:, 1:] - reported))
np.testing.assert_allclose(
    arrivals.values[:, 1:], reported, rtol=625 * 144 * np.finfo(float).eps
)
series = {}
first, second = sys.argv[2:] or ["noop", "joined"]
for name in [first, second]:
    report = root / ("wave-" + name) / "reports"
    assert (report / "bed_storage.csv").read_bytes() == (
        root / name / "reports/bed_storage.csv"
    ).read_bytes()
    s = pd.read_csv(report / "steps.csv", float_precision="round_trip")
    t = duckdb.read_parquet(str(report / "interchange/tc_out.parquet")).df()
    tc = t.set_index(["year", "julian"])["Time of Conc (hr)"].reindex(calendar)
    assert tc.notna().all()
    np.testing.assert_array_equal(s.year, np.repeat(DATES.year, 144))
    np.testing.assert_array_equal(s.day, np.repeat(DATES.dayofyear, 144))
    np.testing.assert_array_equal(
        s.end_s, np.tile(np.arange(600, 86401, 600), len(DATES))
    )
    q = s.mean_m3_s.to_numpy().reshape(-1, 144)
    events = pd.read_csv(
        root / name / "reports/water_events.csv", float_precision="round_trip"
    )
    np.testing.assert_allclose(
        q.sum(1) * 600, events.volume_m3.astype("f"), rtol=4 * np.finfo("f").eps
    )
    load = s.filter(regex="^class").to_numpy().reshape(-1, 144, 5).sum((1, 2))
    np.testing.assert_allclose(
        load, events.outlet_sediment_kg, rtol=144 * 5 * np.finfo(float).eps
    )
    series[name] = q, tc.to_numpy()
    print(
        name,
        "max daily step error m3",
        largest(q.sum(1) * 600 - events.volume_m3.astype("f")),
    )
(q0, t0), (q1, t1) = series.values()
rows = []
for key, (start, end) in WINDOWS.items():
    sl = DATES.slice_indexer(start, end)
    i, j = np.unravel_index(abs(q1[sl] - q0[sl]).argmax(), q0[sl].shape)
    i += sl.start
    k = abs(t1[sl] - t0[sl]).argmax() + sl.start
    rows.append(
        {
            "window": key,
            "date": DATES[i].date(),
            "end_s": (j + 1) * 600,
            "q_a": q0[i, j],
            "q_b": q1[i, j],
            "max_a": q0[sl].max(),
            "max_b": q1[sl].max(),
            "tc_date": DATES[k].date(),
            "tc_h_a": t0[k],
            "tc_h_b": t1[k],
        }
    )
pd.DataFrame(rows).to_csv(root / "waves.csv", index=False, float_format="%.12g")
