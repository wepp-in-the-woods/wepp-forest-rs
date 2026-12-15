"""Compare the P296 daily histories and complete Cedar hillslope passes."""

import subprocess
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261214_cedar_calibration"))
from run import ENV, HILLS, RUST
from score import DAYS

KEYS = ["year", "day", "ofe"]
CASES = ["control", "base0.12", "frost_control", "frost_base0.12"]
EVENTS = [(1981, 49), (1981, 158), (1991, 340), (1983, 48)]


def rust(run, binary):
    b = subprocess.check_output(
        [binary, "run", "p296.run", "--output", "daily"], cwd=run, env=ENV
    )
    f = pd.read_csv(BytesIO(b))
    f["year"] = f.simulation_year + 1979
    f["day"] = f.julian_day
    return f.set_index(KEYS, verify_integrity=True)[["runoff_mm", "sed_leave_kg_m"]]


def native(out):
    # The WAT file contains every day. ELEMENT contains erosion events.
    w = pd.read_csv(
        out / "H296.wat.dat", sep=r"\s+", skiprows=28, header=None, usecols=[0, 1, 2, 5]
    )
    w.columns = ["ofe", "day", "year", "runoff_mm"]
    w = w.set_index(KEYS, verify_integrity=True)
    e = pd.read_csv(
        out / "H296.element.dat",
        sep=r"\s+",
        skiprows=2,
        header=None,
        usecols=[0, 1, 2, 3, 23],
    )
    e.columns = ["ofe", "day", "month", "year", "sed_leave_kg_m"]
    e["year"] += 1979
    e["day"] = pd.to_datetime(e[["year", "month", "day"]]).dt.dayofyear
    sed = e.set_index(KEYS, verify_integrity=True).sed_leave_kg_m
    assert sed.index.isin(w.index).all()
    w["sed_leave_kg_m"] = sed.reindex(w.index, fill_value=0)
    return w


def compare(name, left, right, model):
    assert left.index.equals(right.index)
    assert np.isfinite(left).all().all() and np.isfinite(right).all().all()
    for key in left:
        x, y = left[key], right[key]
        diff = y - x
        idx = diff.abs().idxmax()
        yield {
            "case": name,
            "reference": model,
            "quantity": key,
            "rows": len(x),
            "reference_sum": x.sum(),
            "rust_sum": y.sum(),
            "sum_abs_delta": diff.abs().sum(),
            **dict(zip(x.index.names, idx)),
            "reference_at_max": x[idx],
            "rust_at_max": y[idx],
            "delta_at_max": diff[idx],
        }


def hills(work, parent):
    rows = []
    events = []
    idx = pd.MultiIndex.from_arrays([DAYS.year, DAYS.dayofyear], names=["year", "day"])
    for name, event in zip(CASES, EVENTS):
        path = work / "joined" / name
        new = rust(path / "runs", RUST)
        previous = rust(path / "runs", parent)
        forest = native(path / "output")
        for ofe in (1, 2):
            result = new.xs(ofe, level="ofe")
            assert result.index.equals(idx)
            for label, d in [("Forest", forest), ("Rust parent", previous)]:
                baseline = d.xs(ofe, level="ofe")
                for row in compare(name, baseline, result, label):
                    rows.append({"ofe": ofe, **row})
        for year, day in [event] + {
            "control": [(1983, 321)],
            "frost_base0.12": [(1994, 46)],
        }.get(name, []):
            key = year, day, 2
            events.append(
                {
                    "case": name,
                    "year": year,
                    "day": day,
                    "ofe": 2,
                    "forest_kg_m": forest.loc[key, "sed_leave_kg_m"],
                    "parent_kg_m": previous.loc[key, "sed_leave_kg_m"],
                    "rust_kg_m": new.loc[key, "sed_leave_kg_m"],
                }
            )
    save(work, "p296", rows)
    save(work, "events", events)


def save(work, name, rows):
    pd.DataFrame(rows).to_csv(work / f"{name}.csv", index=False, float_format="%.12g")


def passes(folder):
    cols = ["year", "day", "element", "hill"]
    df = pd.read_csv(folder / "boundary.csv")
    assert len(df) == len(HILLS) * len(DAYS)
    assert set(df.hill) == set(HILLS)
    assert np.ptp(df.hill.to_numpy().reshape(len(HILLS), -1), axis=1).max() == 0
    assert np.array_equal(df.year, np.tile(DAYS.year, len(HILLS)))
    assert np.array_equal(df.day, np.tile(DAYS.dayofyear, len(HILLS)))
    return df.set_index(cols)


def network(work):
    rows = []
    for name in CASES[:2]:
        rows.extend(
            compare(
                name,
                passes(work / "network" / name),
                passes(work / "rust" / name),
                "Forest",
            )
        )
    save(work, "network", rows)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if len(sys.argv) > 2:
        hills(work, Path(sys.argv[2]).resolve())
    else:
        network(work)
