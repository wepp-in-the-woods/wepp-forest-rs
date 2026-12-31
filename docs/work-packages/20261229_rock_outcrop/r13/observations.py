"""Validate the fixed observation panels and their alignment before any new comparison."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

here = Path(__file__).resolve().parent
d7 = here.parents[1] / "20261227_subsurface_hydrology/d7a"
fit = here.parents[1] / "20261228_sediment/fit/results"
sys.path.insert(0, str(d7))
import scores
import snow

x = Path(os.environ["X"])
ref = Path(os.environ["G"]) / "Rule"


def frame(name):
    return pd.read_csv(d7 / f"{name}.csv")


def gauge():
    q = pd.read_csv(d7 / "daily.csv", index_col="date", parse_dates=True)[
        ["obs", "estimated", "native_flag", "F"]
    ]
    assert q.index.equals(scores.CAL) and q.notna().all().all()
    q["A"] = pd.read_csv(x / "A.daily.csv", index_col="date", parse_dates=True).q
    assert q.A.notna().all()
    tab = scores.ref.peaks(q.rename(columns={"F": "sim"}), "blackwood", "full")
    old = frame("floods").query("model=='F'").reset_index(drop=True)
    for k in ["pool", "date"]:
        assert tab[k].astype(str).equals(old[k])
    for k in ["obs", "same", "best", "lag", "obs7", "obs3", "sim7", "sim3"]:
        np.testing.assert_allclose(tab[k], old[k], rtol=2e-9)
    return q


def blocks(folder, daily):
    data = frame("blocks")[["event", "start", "observed"]]
    records = pq.read_table(
        folder / "interchange/gauge_interval.parquet",
        columns=["date", "start_s", "gauge_m3"],
    )
    vol = records["gauge_m3"].to_numpy().reshape(-1, 144)
    assert np.isfinite(vol).all() and (vol >= 0).all()
    assert (
        records["start_s"].to_numpy().reshape(vol.shape) == np.arange(144) * 600
    ).all()
    np.testing.assert_array_equal(
        records["date"].to_numpy(),
        scores.CAL.to_numpy(dtype="datetime64[D]").repeat(144),
    )
    np.testing.assert_allclose(vol.sum(axis=1), daily * 86400, rtol=1e-10, atol=1e-7)
    q = pd.Series(
        vol.reshape(-1, 3).sum(axis=1) / 1800,
        index=pd.date_range("1980-01-01", periods=len(vol) * 48, freq="30min"),
    )
    data["sim"] = q.loc[pd.to_datetime(data.start)].to_numpy()
    assert len(data) == 480 and data.notna().all().all()
    return data


def sediment():
    sed = pd.read_csv(fit / "loads.csv", index_col="date", parse_dates=True)[
        ["observed", "event", "F"]
    ]
    assert (
        sed.index.equals(pd.date_range("1982-01-01", "1992-09-29"))
        and sed.notna().all().all()
    )
    assert sed.event.ne(0).sum() == 282 and sed.event.nunique() == 37
    return sed


def surveys(paths):
    data = {key: np.load(home / "survey.npz") for key, home in paths.items()}
    rows, coverage = snow.grid_rows(
        snow.TERRAIN,
        snow.SNODAS,
        {k: t["swe"] for k, t in data.items()},
        {k: t["depth"] for k, t in data.items()},
        list(paths),
    )
    assert (
        pd.DataFrame(coverage).to_csv(index=False, float_format="%.10g")
        == (snow.S13 / "spatial/coverage.csv").read_text()
    )
    result = pd.DataFrame(rows)
    for k in ["start", "end", "close"]:
        result[k] = result[k].astype(str)
    return result


def prepare(paths):
    for d in paths.values():
        for i in [149, 195, 210, 417]:
            name = d / "hills" / str(i)
            name.parent.mkdir(exist_ok=True)
            if not name.is_symlink():
                name.symlink_to(d / str(i) / "output")
    return snow.station_data(paths, x)


if __name__ == "__main__":
    assert __debug__
    q = gauge()
    print([(key, len(d)) for key, d in scores.periods(q)])
    print("gauge intervals", len(blocks(ref / "f100/output", q.A)))
    print("sediment days", len(sediment()))
    d25 = Path(os.environ["D25"])
    data = surveys({"D25": d25})
    old = frame("grids").query("model=='D25'").reset_index(drop=True)
    for k, refkey in [
        ("grid_mm", "grid_mm"),
        ("D25", "swe_mm"),
        ("D25_depth_m", "depth_m"),
    ]:
        np.testing.assert_allclose(data[k], old[refkey], rtol=1e-9, equal_nan=True)
    annual = snow.station_data({"D25": d25}, x)
    historical = frame("station_years").query("model=='D25'").reset_index(drop=True)
    for k in ["site", "hill", "peak", "observed", "year", "lag"]:
        np.testing.assert_allclose(annual[k], historical[k], rtol=1e-9, equal_nan=True)
    print("Survey rows, matched station proxy-years", len(data), len(annual))
