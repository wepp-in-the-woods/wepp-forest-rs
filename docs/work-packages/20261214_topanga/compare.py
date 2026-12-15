"""Check calendars and summarize Topanga boundary, outlet and fixture differences."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import ENV, HILLS, RUST, SCENARIOS

DAYS = pd.date_range("1980-01-01", "2024-12-31")
OUTLET = 201
CHANNEL = 61


def write(work, filename, rows):
    pd.DataFrame(rows).to_csv(work / filename, index=False, float_format="%.12g")


def compare(case, test, left, right):
    assert left.index.equals(right.index) and left.index.is_unique
    assert left.columns.equals(right.columns)
    for col in left:
        x, y = left[col], right[col]
        assert np.isfinite(x).all() and np.isfinite(y).all()
        delta = y - x
        i = delta.abs().idxmax()
        reduce = "max" if col.startswith("peak_") else "sum"
        key = (
            dict(zip(x.index.names, i)) if isinstance(i, tuple) else {"date": i.date()}
        )
        yield {
            "case": case,
            "test": test,
            "quantity": col,
            "rows": len(x),
            "statistic": reduce,
            "forest": x.agg(reduce),
            "rust": y.agg(reduce),
            "sum_abs_delta": delta.abs().sum(),
            **key,
            "forest_at_max": x[i],
            "rust_at_max": y[i],
            "delta_at_max": delta[i],
        }


def boundary(root):
    path = root / "boundary.csv"
    if not path.exists():
        with path.open("xb") as out:
            subprocess.run(
                [RUST, "pass-boundary", root / "runs/pw0.run", "--forest-sources"],
                env=ENV,
                stdout=out,
                check=True,
            )
    d = pd.read_csv(path)
    assert set(d.hill) == set(HILLS)
    assert np.ptp(d.hill.to_numpy().reshape(len(HILLS), len(DAYS)), axis=1).max() == 0
    assert np.array_equal(d.year, np.tile(DAYS.year, len(HILLS)))
    assert np.array_equal(d.day, np.tile(DAYS.dayofyear, len(HILLS)))
    return d.set_index(["year", "day", "element", "hill"])


def native(root):
    d = np.loadtxt(root / "runs/chanwb.out", skiprows=11)
    assert np.array_equal(d[:, 0], DAYS.year) and np.array_equal(
        d[:, 1], DAYS.dayofyear
    )
    assert (d[:, 2] == OUTLET).all() and (d[:, 3] == CHANNEL).all()
    e = np.loadtxt(root / "output/ebe_pw0.txt", skiprows=9)
    assert (e[:, 10] == OUTLET).all()
    dates = pd.to_datetime({"year": e[:, 2] + 1979, "month": e[:, 1], "day": e[:, 0]})
    assert np.array_equal(dates, DAYS)
    event = pd.DataFrame(
        e[:, 4:7], index=dates, columns=["volume_m3", "peak_m3_s", "outlet_sediment_kg"]
    )
    assert (event >= 0).all().all()
    assert np.array_equal(d[:, 5], event.volume_m3)
    return event


def rust(root):
    d = pd.read_csv(root / "water_events.csv")
    assert np.array_equal(d.year, DAYS.year) and np.array_equal(d.day, DAYS.dayofyear)
    assert (d.element == OUTLET).all()
    d.index = DAYS
    event = d[["volume_m3", "peak_m3_s", "outlet_sediment_kg"]]
    assert (event >= 0).all().all()
    return event


def fixture(root):
    d = pd.read_csv(root / "daily.csv")
    assert (d.ofe == 1).all()
    assert np.array_equal(d.simulation_year + 1979, DAYS.year) and np.array_equal(
        d.julian_day, DAYS.dayofyear
    )
    d.index = DAYS
    native = forest_fixture(root)
    return native, d[native.columns]


def forest_fixture(root):
    water = np.loadtxt(root / "output/H106.wat.dat", skiprows=28, usecols=(0, 1, 2, 5))
    assert (water[:, 0] == 1).all()
    assert np.array_equal(water[:, 1], DAYS.dayofyear) and np.array_equal(
        water[:, 2], DAYS.year
    )
    e = np.loadtxt(
        root / "output/H106.element.dat", skiprows=2, usecols=(0, 1, 2, 3, 7, 23)
    )
    dates = pd.to_datetime({"year": e[:, 3] + 1979, "month": e[:, 2], "day": e[:, 1]})
    assert (e[:, 0] == 1).all() and dates.is_unique and dates.isin(DAYS).all()
    native = pd.DataFrame(
        e[:, 4:], columns=["peak_mm_h", "sed_leave_kg_m"], index=dates
    ).reindex(DAYS, fill_value=0)
    native["runoff_mm"] = water[:, 3]
    return native


def hill_area(root):
    # One OFE per hill. Use WAT Area (m²) from the first simulated day.
    area = 0.0
    for hill in HILLS:
        with (root / f"output/H{hill}.wat.dat").open() as f:
            row = next(
                line.split() for line in f if line.split() and line.split()[0].isdigit()
            )
        assert row[:3] == ["1", "1", "1980"]
        area += float(row[19])
    return area


def report(work):
    rows, focal = [], []
    for folder in sorted((work / "fixtures").iterdir()):
        left, right = fixture(folder)
        rows.extend(compare(folder.name, "OFE1", left, right))
        for col in left:
            day = "1986-02-15"
            focal.append(
                {
                    "case": folder.name,
                    "date": day,
                    "quantity": col,
                    "forest": left.loc[day, col],
                    "rust": right.loc[day, col],
                }
            )
    assert len(focal) == 15
    write(work, "hill106.csv", rows)
    write(work, "feb1986.csv", focal)
    rows = []
    for name in SCENARIOS:
        root = work / name
        rows.extend(
            compare(name, "passes", boundary(root / "forest"), boundary(root / "rust"))
        )
    write(work, "boundary.csv", rows)
    rows, totals = [], []
    for name in SCENARIOS:
        root = work / name
        baseline = native(root / "forest")
        area = hill_area(root / "forest")
        for model, data in [
            ("forest", baseline),
            ("rust", rust(root / "rust/routed")),
            ("shared", rust(root / "forest/shared")),
        ]:
            if model != "forest":
                rows.extend(compare(name, model, baseline, data))
            for period, frame in [("1980-2024", data), ("2020", data.loc["2020"])]:
                totals.append(
                    {
                        "case": name,
                        "model": model,
                        "period": period,
                        "days": len(frame),
                        "volume_m3": frame.volume_m3.sum(),
                        "area_m2": area,
                        "depth_mm": 1000 * frame.volume_m3.sum() / area,
                        "sediment_kg": frame.outlet_sediment_kg.sum(),
                        "peak_m3_s": frame.peak_m3_s.max(),
                        "peak_date": frame.peak_m3_s.idxmax().date(),
                    }
                )
    write(work, "outlet.csv", rows)
    write(work, "totals.csv", totals)


if __name__ == "__main__":
    report(Path(sys.argv[1]).resolve())
