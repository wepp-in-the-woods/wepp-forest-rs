"""Use original clock and class checks and paired absolute changes. No model execution."""

import hashlib
import re
import runpy
import sys
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from short import hills, z

here = Path(__file__).resolve().parent
arms = [
    "ref",
    "observed",
    "fast",
    "coarse",
    "one",
    "bis6",
    "bis4",
    "new6",
    "new4",
    "new2",
    "mid",
    "bound",
    "rate",
]
sys.argv = ["verify.py", str(z)]
records = runpy.run_path(str(here.parents[2] / "20261228_groundwater/gw5/verify.py"))[
    "records"
]
screen = "surface lateral basal total ET store".split()


def digest(d):
    return {
        str(f.relative_to(d)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in d.rglob("*")
        if f.is_file()
    }


def read(folder, i):
    text = (folder / "log").read_text()
    bounds = re.findall(
        r"balance=(\w+) days=366 .*?max_signed_m3=(\S+) bound_m3=(\S+)", text
    )
    assert len(bounds) == 5 and all(abs(float(v)) <= float(b) for _, v, b in bounds)
    d = folder / "output"
    w = pq.read_table(
        d / "interchange/H.wat.parquet",
        columns=[
            "year",
            "julian",
            "Area",
            "Ep",
            "Es",
            "Er",
            "SoilWaterTotal",
            "Snow-Water",
        ],
    ).to_pandas()
    assert w.year.eq(1980).all() and w.julian.nunique() == 366
    by = w.groupby("julian")
    area = by.Area.sum().iloc[0]
    assert np.allclose(by.Area.sum(), area)
    stock = (w.SoilWaterTotal * w.Area).groupby(w.julian).sum() / area
    et = ((w.Ep + w.Es + w.Er) * w.Area).sum() / area
    t = pq.read_table(d / f"interchange/H{i}.recharge.parquet").to_pandas()
    assert np.array_equal(
        pd.to_datetime(t.date), pd.date_range("1980-01-01", "1980-12-31")
    )
    np.testing.assert_allclose(
        np.stack(t.class_kg).sum(axis=1), t.sediment_kg, atol=1e-8
    )
    intervals = np.array(
        [
            np.frombuffer(v, dtype="<f8", offset=580).reshape(144, 6)[:, 0]
            if key[2] == 2
            else np.zeros(144)
            for key, v, *_ in records((d / f"H{i}.hbp").read_bytes(), i, False)
        ]
    )
    np.testing.assert_allclose(
        intervals.sum(axis=1), t.surface_m3, atol=1e-8, rtol=1e-9
    )
    daily = t.surface_m3.to_numpy() * 1000 / area
    total = t[["surface_m3", "lateral_m3", "bottom_drainage_m3"]].sum() * 1000 / area
    result = dict(
        area_m2=area,
        surface=total.iloc[0],
        lateral=total.iloc[1],
        basal=total.iloc[2],
        total=total.sum(),
        ET=et,
        store=stock.iloc[-1],
        sediment_kg=t.sediment_kg.sum(),
        peak10_m3_s=intervals.max() / 600,
        peak_slot=intervals.argmax(),
        max_hill_residual_m3=abs(float(dict((k, v) for k, v, _ in bounds)["hill"])),
    )
    return result, daily, stock, intervals


def work(folder, i, geom):
    lines = [
        s[5:]
        for s in (folder / "log").read_text().splitlines()
        if s.startswith("WORK ")
    ]
    frame = pd.read_csv(
        StringIO("\n".join(lines)),
        sep=" ",
        names="day ofe hydro_ns sed_ns advances kept incoming issued seconds return_m3 runon_m3 out_m3".split(),
    )
    costs = frame.groupby("day").hydro_ns.first() / 1e9
    assert len(costs) == 366 and len(frame) == 366 * frame.ofe.max()
    for j, g in frame.groupby("ofe"):
        yield dict(
            geometry=geom,
            hill=i,
            ofe=j,
            hydrology_s_all_ofes=costs.sum(),
            slowest_day=costs.idxmax(),
            slowest_hydrology_s=costs.max(),
            sediment_s=g.sed_ns.sum() / 1e9,
            **g[
                [
                    "advances",
                    "kept",
                    "incoming",
                    "issued",
                    "seconds",
                    "return_m3",
                    "runon_m3",
                    "out_m3",
                ]
            ]
            .sum()
            .to_dict(),
        )


def main():
    data = []
    counts = []
    for geom in ("rect", "g2"):
        for i in hills:
            root = z / "runs"
            ref = root / "ref" / geom / str(i)
            a, first, stock, intervals = read(ref, i)
            for arm in arms:
                folder = root / arm / geom / str(i)
                assert (folder / "status").exists(), folder
                wall, user, kernel, rss = map(
                    float, (folder / "time").read_text().splitlines()[-1].split(",")
                )
                result = dict(
                    geometry=geom,
                    hill=i,
                    model=arm,
                    wall_s=wall,
                    cpu_s=user + kernel,
                    peak_MiB=rss / 1024,
                    status=int((folder / "status").read_text()),
                )
                data.append(result)
                if result["status"] != 0:
                    continue
                if arm == "observed":
                    assert digest(folder / "output") == digest(ref / "output")
                    counts.extend(work(folder, i, geom))
                b, daily, closing, times = read(folder, i)
                result.update(b)
                result.update({"delta_" + k: b[k] - a[k] for k in screen})
                result.update(
                    max_annual_mm=max(abs(b[k] - a[k]) for k in screen),
                    peak_shift_min=10 * (b["peak_slot"] - a["peak_slot"]),
                    peak_pct=100 * (b["peak10_m3_s"] / a["peak10_m3_s"] - 1)
                    if a["peak10_m3_s"]
                    else np.nan,
                    sed_pct=100 * (b["sediment_kg"] / a["sediment_kg"] - 1)
                    if a["sediment_kg"]
                    else np.nan,
                    abs_daily_sum_mm=sum(abs(daily - first)),
                    worst_day_mm=max(abs(daily - first)),
                    max_stock_diff_mm=max(abs(closing - stock)),
                    max_10min_diff_m3_s=np.abs(times - intervals).max() / 600,
                )
    pd.DataFrame(counts).to_csv(here / "work.csv", index=False, float_format="%.12g")
    d = pd.DataFrame(data)
    d.to_csv(here / "times.csv", index=False, float_format="%.12g")
    print(
        d.groupby("model")
        .agg(
            n=("status", "size"),
            fail=("status", "sum"),
            cpu=("cpu_s", "sum"),
            max_mm=("max_annual_mm", "max"),
            daily=("worst_day_mm", "max"),
            peak=("peak_pct", lambda s: s.abs().max()),
            lag=("peak_shift_min", lambda s: s.abs().max()),
            sed=("sed_pct", lambda s: s.abs().max()),
        )
        .to_string()
    )


if __name__ == "__main__":
    main()
