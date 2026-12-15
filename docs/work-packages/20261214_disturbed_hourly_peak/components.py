"""Audit the hourly source arrays used by WB16 against the unmodified release output."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
out = root / "peak-study"
rain = pd.read_pickle(root / "peak-days.pkl")
days = pd.date_range("2000", "2099-12-31")
examples = pd.read_csv(out / "storms.csv", parse_dates=["date"])
examples = pd.concat(
    [
        examples[["id", "date"]],
        pd.DataFrame({"id": [20], "date": [pd.Timestamp("2088-11-12")]}),
    ]
)
records = []
examples_h = []
for i, g in rain.groupby("id"):
    folder = root / f"observed/{i}"
    name = f"output/H{i}.pass.parquet"
    base = pd.read_parquet(root / f"open/{i}" / name)
    other = pd.read_parquet(folder / name)
    pd.testing.assert_frame_equal(base, other, check_exact=True)
    area = float(pd.read_csv(out / "histories.csv").set_index("id").loc[i, "area_m2"])
    with (folder / "log").open() as f:
        lines = [
            s[5:].replace("[", "").replace("]", "").replace(",", "")
            for s in f
            if s.startswith("WB16 ")
        ]
    trace = np.loadtxt(lines)
    assert trace.shape[1] == 50
    idx = trace[:, 0].astype(int)
    q = trace[:, 1] * 1000
    excess = trace[:, 2:26] * 1000
    returned = trace[:, 26:] * 1000
    net = excess + returned
    peak = net.max(axis=1)
    hour = net.argmax(axis=1)
    np.testing.assert_allclose(net.sum(axis=1), q, atol=1e-8)
    np.testing.assert_allclose(base.runvol.to_numpy()[idx] * 1000 / area, q, atol=1e-8)
    np.testing.assert_allclose(
        base.peakro.to_numpy()[idx] * 3600000 / area, peak, atol=1e-8
    )
    assert np.array_equal(idx, np.flatnonzero(base.runvol > 0))
    frame = pd.DataFrame(
        {
            "date": days[idx],
            "peak_hour": hour + 1,
            "excess_mm": excess.sum(axis=1),
            "saturation_mm": returned.sum(axis=1),
            "excess_at_peak": excess[np.arange(len(idx)), hour],
            "return_at_peak": returned[np.arange(len(idx)), hour],
            "return_hours": (returned > 0).sum(axis=1),
            "first_bin_return_mm": returned[:, 0],
        }
    )
    for event in examples[examples.id == i].itertuples():
        j = frame.index[frame.date == event.date][0]
        examples_h.append(
            pd.DataFrame(
                {
                    "id": i,
                    "date": event.date,
                    "hour": np.arange(1, 25),
                    "excess_mm": excess[j],
                    "saturation_mm": returned[j],
                    "total_mm": net[j],
                }
            )
        )
    combined = g.merge(frame, how="left", on="date", validate="one_to_one")
    assert (combined.peak_hour.isna() == (combined.open_mm == 0)).all()
    water = pd.read_parquet(folder / f"output/H{i}.wat.parquet")
    assert np.array_equal(water.julian, days.dayofyear) and np.allclose(
        water.Area, area
    )
    water.index = days
    for k in ["P", "RM", "Snow-Water", "Interception"]:
        combined[k] = combined.date.map(water[k])
    records.append(combined)
all_days = pd.concat(records, ignore_index=True)
pd.concat(examples_h).to_csv(out / "hours.csv", index=False, float_format="%.12g")
print(
    "timing",
    all_days.loc[all_days.saturation_mm > 0, ["return_hours"]].value_counts().head(),
)
all_days["liquid_above_precip"] = all_days.RM > all_days.P + 1e-6
all_days["ratio"] = all_days.open_peak / all_days.peak_input
z = all_days[all_days.ratio > 1]
print(
    "above",
    len(z),
    "rm>P",
    z.liquid_above_precip.sum(),
    "return",
    sum(z.return_at_peak > 0),
    "no saturation",
    sum(z.saturation_mm == 0),
    "all >5 rm>P",
    z.loc[z.ratio > 5, "liquid_above_precip"].sum(),
)
print("old vs new", z.groupby(["liquid_above_precip", z.april > z.peak_input]).size())
print(
    "return bins",
    all_days.loc[all_days.saturation_mm > 0, "peak_hour"].value_counts().head(),
)
print(
    z.nlargest(3, "ratio")[
        [
            "id",
            "date",
            "P",
            "RM",
            "excess_mm",
            "saturation_mm",
            "peak_hour",
            "return_at_peak",
            "open_peak",
        ]
    ].to_string(index=False)
)
z.nlargest(25, "ratio").to_csv(
    out / "open_extremes.csv", index=False, float_format="%.12g"
)
all_days.to_pickle(root / "open-days.pkl")
ret = all_days[all_days.saturation_mm > 0]
print("first hour", len(ret), sum(ret.first_bin_return_mm == ret.saturation_mm))
assert (ret.first_bin_return_mm == ret.saturation_mm).all()
legacy = all_days[all_days.april > all_days.peak_input].copy()
assert len(legacy) == 2007 and (legacy.melt_depth == 0).all()
np.testing.assert_allclose(legacy.ret_sum, legacy.returned, atol=1e-5)
legacy["hourly_upper_mm_h"] = legacy.ret_peak + (legacy.q - legacy.returned).clip(
    lower=0
)
print(
    "beyond upper with rounding", sum(legacy.april - 0.0005 > legacy.hourly_upper_mm_h)
)
cols = [
    "id",
    "date",
    "peak_input",
    "april",
    "q",
    "returned",
    "seconds",
    "ret_peak",
    "packed_rate",
    "hourly_upper_mm_h",
    "rust",
    "open_peak",
    "open_mm",
    "excess_mm",
    "saturation_mm",
    "peak_hour",
]
legacy[cols].to_csv(out / "legacy_exceedances.csv", index=False, float_format="%.12g")
z.groupby(
    ["liquid_above_precip", (z.return_at_peak > 0).rename("return_at_peak")]
).size().rename("days").reset_index().to_csv(out / "open_counts.csv", index=False)
assert len(ret) == 3850
assert (legacy.seconds > 0).all() and (legacy.returned > 0).all()
assert (legacy.ret_peak <= legacy.peak_input).all()
assert (legacy.q <= legacy.rain_depth).all()
assert sum(legacy.packed_rate > legacy.peak_input) == 1486
assert sum(legacy.april - 0.0005 > legacy.hourly_upper_mm_h) == 1992
assert sum(legacy.april - 0.0005 > legacy.q) == 1141
