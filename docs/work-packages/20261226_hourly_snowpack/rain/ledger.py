"""Recover Cedar daily hill inputs, storage and exports from complete histories."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from overlap import table

DATES = pd.date_range("1980-01-01", "2003-12-31")
FROST = Path(__file__).resolve().parents[2] / "20261214_cedar_calibration/frost"
FIELDS = {
    "P": "precip",
    "RM": "liquid",
    "SoilWaterTotal": "soil",
    "frozwt": "ice",
    "Snow-Water": "swe",
    "InterceptionStorage": "carry",
    "Dp": "deep",
}
EXPORT = {"runvol": "surface", "sbrunv": "lateral", "gwbfv": "base"}


def read(file, cols):
    t = table(file, ["year", "julian", *cols])
    x = {k: c.reshape(len(DATES), -1) for k, c in t.items()}
    assert (x.pop("year") == DATES.year.to_numpy()[:, None]).all()
    assert (x.pop("julian") == DATES.day_of_year.to_numpy()[:, None]).all()
    return x


def chunk(job):
    path, ids = job
    area = 0.0
    total = 0.0
    for i in ids:
        folder = path / str(i) / "interchange"
        t = read(
            folder / "H.wat.parquet",
            [*FIELDS, "Ep", "Es", "Er", "Area", "OFE", "Tile", "Irr"],
        )
        p = read(folder / "H.pass.parquet", [*EXPORT, "drrunv", "gwdsv"])
        a = t["Area"][0]
        assert (t["Area"] == a).all() and (t["OFE"] == np.arange(1, len(a) + 1)).all()
        assert not (
            t["Tile"].any() or t["Irr"].any() or p["drrunv"].any() or p["gwdsv"].any()
        )
        area += a.sum()
        x = {name: (t[k] * a).sum(axis=1) for k, name in FIELDS.items()}
        x["et"] = ((t["Ep"] + t["Es"] + t["Er"]) * a).sum(axis=1)
        x.update({name: p[k].ravel() * 1000 for k, name in EXPORT.items()})
        total += np.column_stack(list(x.values()))
    return area, total, list(x)


def daily(name):
    return pd.read_csv(FROST / name, index_col="date", parse_dates=True).loc[DATES]


def recover(work, path, workers):
    with ProcessPoolExecutor(workers) as pool:
        results = list(
            pool.map(
                chunk,
                [(work / path, ids) for ids in np.array_split(np.arange(1, 865), 24)],
            )
        )
    area, values, keys = zip(*results, strict=True)
    df = pd.DataFrame(sum(values) / sum(area), index=DATES, columns=keys[0])
    name = path.split("/")[0]
    if name == "historical":
        df["q"] = daily("daily.csv").Calibrated
        states = daily("on.csv")
        np.testing.assert_allclose(df.ice, states.frozen_mm, rtol=0, atol=1e-9)
        np.testing.assert_allclose(df.swe, states.swe_mm, rtol=0, atol=1e-9)
    else:
        outlet = read(
            work / name / "out/interchange/chanwb.parquet", ["Elmt_ID", "Outflow (m^3)"]
        )
        assert (outlet["Elmt_ID"] == 1235).all()
        df["q"] = outlet["Outflow (m^3)"].ravel() / 86400
    print(name, sum(area), df.loc["1999-11-25"].round(4), flush=True)
    df.to_parquet(work / f"{name}.parquet")


if __name__ == "__main__":
    for path in ["historical", "former-limit/hills"]:
        recover(Path(sys.argv[1]), path, int(sys.argv[2]))
