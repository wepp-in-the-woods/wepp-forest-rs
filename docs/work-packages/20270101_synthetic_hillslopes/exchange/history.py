"""Rectangular Blackwood daily and hourly comparisons with matched archived outputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

cache = Path(sys.argv[1]) / "cache"
out = Path(sys.argv[2])
old = (
    Path(__file__).resolve().parents[2]
    / "20261231_wbt_variable_width_mofe/stage4c/hourly/flow10"
)
reference = (
    pd.read_csv(old / "fine_totals.csv")
    .query('shape=="rect"')
    .set_index(["hill", "mode"])
)
catalog = {
    "hour": "r1/hour",
    "adaptive": "trials/hold10",
    "ten": "r1/ten",
    "fine": "ref/fine",
}
days = pd.date_range("1980-01-01", "2025-12-31")
scores = []
changes = []
events = []


def shifted(mask, steps):
    z = np.zeros(mask.size, dtype=bool)
    z[steps:] = mask.ravel()[:-steps]
    return z.reshape(mask.shape)


def gaps(a, b):
    return abs(a - b).sum()


for hill in (350, 547, 548, 549, 581):
    frames, water = {}, {}
    for name, folder in catalog.items():
        p = cache / folder / "rect" / str(hill)
        frame = pd.read_parquet(p / "data.parquet")
        assert frame.index.equals(days)
        frames[name] = frame
        hourly = np.load(p / "bins.npz")["hourly"]
        for j, col in enumerate(("surface_m3", "sediment_kg")):
            np.testing.assert_allclose(
                hourly[:, :, j].sum(axis=1) * (3600 if j == 0 else 1),
                frame[col],
                atol=1e-8,
                rtol=1e-9,
            )
        water[name] = hourly[:, :, 0] * 3600
    flags = frames["adaptive"]["mask"].to_numpy()[:, None] & (1 << np.arange(24)) != 0
    switches = ~flags & shifted(flags, 1)
    window = switches | shifted(switches, 1)
    diff = abs(water["adaptive"] - water["ten"])
    changes.append(
        {
            "hill": hill,
            "hours": flags.size,
            "refined": int(flags.sum()),
            "first_hour": int(switches.sum()),
            "two_hours": int(window.sum()),
            "gap_m3": diff.sum(),
            "first_hour_gap_m3": diff[switches].sum(),
            "two_hour_gap_m3": diff[window].sum(),
        }
    )
    # Locate the largest deterioration relative to hourly on each hill, with context.
    f = water["fine"]
    delta = abs(water["adaptive"] - f) - abs(water["hour"] - f)
    day, hour = np.unravel_index(delta.argmax(), delta.shape)
    for j in range(max(0, hour - 3), min(24, hour + 4)):
        events.append(
            dict(
                hill=hill,
                date=str(days[day].date()),
                hour=j,
                ten_min_exchange=int(flags[day, j]),
                largest=int(j == hour),
                **{k + "_m3": a[day, j] for k, a in water.items()},
                **{k + "_day_m3": a[day].sum() for k, a in water.items()},
            )
        )
    for name in ("hour", "adaptive", "ten"):
        a = frames[name]
        for ref in ("fine", "ten"):
            b = frames[ref]

            def annual(t):
                return [
                    d + pd.Timedelta(hours=int(t.loc[d, "peak_hour"]))
                    for d in t.peak_m3_s.groupby(t.index.year).idxmax()
                ]

            row = {
                "hill": hill,
                "schedule": name,
                "reference": ref,
                "days": len(days),
                "years": 46,
                "annual_shifts": sum(
                    x != y for x, y in zip(annual(a), annual(b), strict=True)
                ),
                "surface_m3": a.surface_m3.sum(),
                "ref_surface_m3": b.surface_m3.sum(),
                "sediment_kg": a.sediment_kg.sum(),
                "ref_out_kg": b.sediment_kg.sum(),
                "dep_kg": a.dep_kg.sum(),
                "ref_dep_kg": b.dep_kg.sum(),
                "matched_kg": np.minimum(a.dep_kg, b.dep_kg).sum(),
                "excess_kg": (a.dep_kg - b.dep_kg).clip(lower=0).sum(),
                "hourly_water_abs_m3": gaps(water[name], water[ref]),
                "daily_water_abs_m3": gaps(a.surface_m3, b.surface_m3),
                "peak_abs_m3_s": gaps(a.peak_m3_s, b.peak_m3_s),
                "ref_peak_sum_m3_s": b.peak_m3_s.sum(),
                "out_abs_kg": gaps(a.sediment_kg, b.sediment_kg),
            }
            if ref == "fine":
                r = reference.loc[hill, "hold10" if name == "adaptive" else name]
                for k in r.index.intersection(row.keys()).difference(["reference"]):
                    np.testing.assert_allclose(row[k], r[k], rtol=1e-10, atol=1e-8)
            scores.append(row)
for file, rows in (
    ("blackwood", scores),
    ("transitions", changes),
    ("exceptions", events),
):
    pd.DataFrame(rows).to_csv(out / (file + ".csv"), index=False)
