"""Summarize complete, date-matched panel outputs. Preserve all trial dispositions."""

import datetime as dt
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from hills import cases


def read(name):
    return pd.read_csv(name, float_precision="round_trip")


def save(data, path):
    pd.DataFrame(data).to_csv(
        path, index=False, float_format="%.11g", lineterminator="\n"
    )


def check(x, y):
    if not x.index.is_unique or not y.index.is_unique or not x.index.equals(y.index):
        raise ValueError(
            f"Keys {len(x)} {len(y)} {x.index.symmetric_difference(y.index)[:2]}"
        )


def measure(name, k, a, b, stock=False):
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if not np.isfinite(x + y).all():
        raise ValueError(f"non-finite {k}")
    gaps = np.abs(x - y)
    p = int(gaps.argmax())
    first = np.flatnonzero(gaps > 0)
    first = int(first[0]) if len(first) else None
    fn = (lambda v: v[-1]) if stock else math.fsum
    return {
        "case": name,
        "quantity": k,
        "days": len(a),
        "basis": ("opening" if k == "opening" else "closing") if stock else "sum",
        "beta": fn(x),
        "rust": fn(y),
        "max_abs": gaps[p],
        "max_date": a.index[p],
        "beta_at_max": x[p],
        "rust_at_max": y[p],
        "first_printed_difference": a.index[first] if first is not None else None,
        "beta_first": x[first] if first is not None else None,
        "rust_first": y[first] if first is not None else None,
    }


def summarize(t):
    folder, name, row = t
    start = int(row["first_year"])
    count = int(row["ofes"])
    base = folder / name
    n = base / "beta"
    r = base / "rust"
    status = {
        "case": name,
        "input": row["run"],
        "start": start,
        "years": int(row["years"]),
        "ofes": count,
        "balance": "daily" if name == "variant/bed-daily" else row["balance"],
        "soil": row["soil"],
        "ksflag": row["ksflag"],
        "wq": row["wq_config"],
        "beta": (n / "status").read_text(),
        "rust": (r / "status").read_text(),
        "matched": 0,
    }
    if status["beta"] != "complete" or status["rust"] != "complete":
        return status, [], [], [], []
    try:
        wat = next((n / "output").glob("*.wat.dat"))
        with wat.open() as stream:
            for j, s in enumerate(stream):
                if s.split()[:3] == ["OFE", "J", "Y"]:
                    break
        x = pd.read_csv(wat, sep=r"\s+", skiprows=j + 3, header=None)
        if x.shape[1] != 25:
            raise ValueError(f"wat {x.shape}")
        y = read(r / "daily.csv")
        x.index = pd.MultiIndex.from_arrays(
            [x[0], x[2], x[1]], names=["ofe", "year", "day"]
        )
        y.index = pd.MultiIndex.from_arrays(
            [y.ofe, y.simulation_year + start - 1, y.julian_day], names=x.index.names
        )
        x = x.sort_index()
        y = y.sort_index()
        check(x, y)
        assert (
            len(x)
            == count
            * (dt.date(start + int(row["years"]), 1, 1) - dt.date(start, 1, 1)).days
        )
        status["matched"] = len(x)
        results = []
        detail = []
        chemistry = []
        events = []
        for ofe in range(1, count + 1):
            a = x.loc[ofe].copy()
            b = y.loc[ofe].copy()
            a.index = b.index = [f"{yr:04d}-{day:03d}" for yr, day in a.index]
            for i, k in [
                (5, "runoff_mm"),
                (16, "qofe_mm"),
                (12, "lateral_flow_mm"),
                (9, "deep_percolation_mm"),
                (20, "soil_water_total_mm"),
                (15, "snow_water_mm"),
                (17, "tile_mm"),
                (18, "irrigation_mm"),
            ]:
                if k not in b:
                    if k in ("tile_mm", "irrigation_mm") and not a[i].any():
                        continue
                    raise ValueError(k)
                results.append(
                    dict(ofe=ofe, **measure(name, k, a[i], b[k], i in [20, 15]))
                )
            if name in (
                "tile/hourly",
                "tile/daily",
                "management/release_audit/furrow-depletion",
                "variant/bed-high",
                "variant/bed-low",
                "variant/bed-open",
                "variant/depth-shallow",
            ):
                data = pd.DataFrame(index=a.index)
                data["case"] = name
                data["date"] = a.index
                for idx, key in [
                    (3, "precipitation_mm"),
                    (5, "runoff_mm"),
                    (9, "deep_percolation_mm"),
                    (12, "lateral_flow_mm"),
                    (15, "snow_water_mm"),
                    (17, "tile_mm"),
                    (18, "irrigation_mm"),
                    (20, "soil_water_total_mm"),
                ]:
                    data["beta_" + key] = a[idx]
                    data["rust_" + key] = b.get(key, 0)
                detail = data.to_dict("records")
        if row["wq_config"]:
            a, b = [
                read(p / "ledger.csv")
                .set_index(["ofe", "species", "year", "month", "day"])
                .sort_index()
                for p in (n, r)
            ]
            check(a, b)
            for (o, s), aa in a.groupby(level=[0, 1]):
                bb = b.loc[(o, s)]
                aa = aa.droplevel([0, 1])
                aa.index = bb.index = [
                    f"{year:04d}-{month:02d}-{day:02d}" for year, month, day in aa.index
                ]
                for k in [
                    "applied",
                    "wet",
                    "harvest",
                    "runoff",
                    "sediment",
                    "bottom",
                    "gas",
                    "decay",
                    "closing",
                ]:
                    chemistry.append(
                        dict(
                            ofe=o,
                            species=s,
                            **measure(name, k, aa[k], bb[k], k == "closing"),
                        )
                    )
                chemistry.append(
                    dict(
                        ofe=o,
                        species=s,
                        **measure(
                            name,
                            "opening",
                            aa.opening.iloc[:1],
                            bb.opening.iloc[:1],
                            True,
                        ),
                    )
                )
        # EBE is an event report. Only compare recorded event dates, and
        # retain Rust export on all remaining dates as an explicit separate total.
        lines = next((n / "output").glob("*.ebe.dat")).read_text().splitlines()
        try:
            assert "Sed.Del" in lines[1]
            pairs = {}
            for l in lines[3:]:
                v = l.split()
                if not v or not v[0].isdigit():
                    continue
                d, m, yr = map(int, v[:3])
                date = dt.date(start + yr - 1, m, d)
                key = (date.year, date.timetuple().tm_yday)
                assert key not in pairs
                pairs[key] = float(v[12])
            leave = y.loc[count].sed_leave_kg_m
            assert set(pairs) <= set(leave.index)
            events.append(
                {
                    "case": name,
                    "terminal_ofe": count,
                    "beta_dates": len(pairs),
                    "beta_export_kg_m": math.fsum(pairs.values()),
                    "rust_same_dates_kg_m": math.fsum(leave.loc[k] for k in pairs),
                    "rust_other_dates_kg_m": math.fsum(leave.drop(list(pairs))),
                    "rust_full_kg_m": math.fsum(leave),
                }
            )
            status["event_read"] = "complete"
        except (IndexError, ValueError, AssertionError):
            status["event_read"] = "unresolved"
        return status, results, events, chemistry, detail
    except (
        OSError,
        ValueError,
        AssertionError,
        KeyError,
        IndexError,
        StopIteration,
    ) as e:
        print(name, e, flush=True)
        status["issue"] = type(e).__name__
        status["matched"] = 0
        return status, [], [], [], []


if __name__ == "__main__":
    source, work, output = map(Path, sys.argv[1:])
    output.mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        data = list(pool.map(summarize, [(work, n, r) for n, r in cases(source)]))
    for i, fn in enumerate(["panel", "water", "sediment", "chemistry", "focus"]):
        vals = [v for result in data for v in ([result[0]] if i == 0 else result[i])]
        print(fn, len(vals), flush=True)
        save(vals, output / (fn + ".csv"))
