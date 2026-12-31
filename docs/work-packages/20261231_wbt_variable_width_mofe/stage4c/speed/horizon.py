"""Compare independent four-year continuous replays to the saved reference prefix."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from short import run, x, z

here = Path(__file__).resolve().parent
# Only use original, completed hill passes. No altered erosion parameters.
jobs = [(arm, i) for arm in ("g2", "rect") for i in [31, 350, 581, 199, 432, 179]] + [
    ("rect", 549),
    ("g2", 548),
]
years = 4


def launch(job):
    arm, i = job
    assert (x / arm / str(i) / "ok").is_file()
    run(("bound", arm, i), years)


if __name__ == "__main__" and "--run" in sys.argv:
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(launch, jobs))


def evaluate():
    from results import records, screen

    def data(folder, i):
        d = folder / "output"
        table = d / "interchange"
        t = pq.read_table(table / f"H{i}.recharge.parquet").slice(0, 1461).to_pandas()
        t.index = pd.to_datetime(t.date)
        assert t.index.equals(pd.date_range("1980-01-01", "1983-12-31"))
        w = pq.read_table(
            table / "H.wat.parquet",
            columns=["year", "julian", "Area", "Ep", "Es", "Er", "SoilWaterTotal"],
            filters=[("year", "<=", 1983)],
        ).to_pandas()
        w["et"] = (w.Ep + w.Es + w.Er) * w.Area
        w["soil"] = w.SoilWaterTotal * w.Area
        totals = w.groupby(["year", "julian"])[["Area", "et", "soil"]].sum()
        assert (totals.index.get_level_values("julian") == t.index.dayofyear).all()
        area = totals.Area.iloc[0]
        assert np.allclose(totals.Area, area)
        out = t[["surface_m3", "lateral_m3", "bottom_drainage_m3"]] * 1000 / area
        out.columns = screen[:3]
        out["total"] = out.sum(axis=1)
        out["ET"] = totals.et.to_numpy() / area
        out["store"] = totals.soil.to_numpy() / area
        out["sediment_kg"] = t.sediment_kg
        arr = np.zeros((1461, 144))
        for (year, j, kind), v, _, _ in records(
            (d / f"H{i}.hbp").read_bytes(), i, False
        ):
            if year > 1983:
                break
            if kind == 2:
                k = (pd.Timestamp(year, 1, 1) - t.index[0]).days + j - 1
                arr[k] = np.frombuffer(v, dtype="<f8", offset=580).reshape(144, 6)[:, 0]
        np.testing.assert_allclose(arr.sum(axis=1), t.surface_m3, atol=1e-8, rtol=1e-9)
        return out, arr

    output = []
    cost = []
    for arm, i in jobs:
        folder = z / "years4/bound" / arm / str(i)
        assert int((folder / "status").read_text()) == 0
        bounds = re.findall(
            r"balance=(\w+) days=1461 .*?max_signed_m3=(\S+) bound_m3=(\S+)",
            (folder / "log").read_text(),
        )
        assert len(bounds) == 5 and all(abs(float(v)) <= float(b) for _, v, b in bounds)
        wall, user, kern, rss = map(float, (folder / "time").read_text().split(","))
        cost.append(
            dict(
                geometry=arm,
                hill=i,
                wall_s=wall,
                cpu_s=user + kern,
                peak_MiB=rss / 1024,
            )
        )
        a, pa = data(x / arm / str(i), i)
        b, pb = data(folder, i)
        for yr, g in a.groupby(a.index.year):
            trial = b.loc[g.index]
            delta = trial - g
            mask = a.index.year == yr
            old, new = pa[mask], pb[mask]
            diff = delta[screen].sum().to_dict()
            diff["store"] = delta["store"].iloc[-1]
            output.append(
                dict(
                    geometry=arm,
                    hill=i,
                    year=yr,
                    **diff,
                    max_annual_mm=max(map(abs, diff.values())),
                    max_day_mm=delta.surface.abs().max(),
                    sum_abs_mm=delta.surface.abs().sum(),
                    max_soil_mm=delta.store.abs().max(),
                    peak_shift_min=(new.argmax() - old.argmax()) * 10,
                    peak_pct=100 * (new.max() / old.max() - 1)
                    if old.max() > 0
                    else np.nan,
                    reference_kg=g.sediment_kg.sum(),
                    delta_kg=delta.sediment_kg.sum(),
                    sed_pct=100 * delta.sediment_kg.sum() / g.sediment_kg.sum()
                    if g.sediment_kg.sum() > 0
                    else np.nan,
                )
            )
    df = pd.DataFrame(output)
    df.to_csv(here / "years.csv", index=False, float_format="%.12g")
    pd.DataFrame(cost).to_csv(here / "longer.csv", index=False, float_format="%.12g")
    print(df.drop(columns=["geometry", "hill", "year"]).abs().max())
    print(df.nlargest(2, "max_annual_mm").to_string(index=False))


if __name__ == "__main__" and "--run" not in sys.argv:
    evaluate()
