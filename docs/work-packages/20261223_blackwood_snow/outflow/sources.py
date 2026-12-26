"""Pinned public observations. Acquisition is explicit and separate from analysis."""

import hashlib
import shutil
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CDP = "https://doi.pangaea.de/10.1594/PANGAEA.{}?format=textfile"
ENV = "https://www.envidat.ch/dataset/{}/resource/{}/download/{}"
SOURCES = {
    "774221.tab": (
        CDP.format(774221),
        "6c3b3ea0da00a6531b9df90113e249cba9ce2550ac1f171d3868ee1d305ecd49",
    ),
    "774238.tab": (
        CDP.format(774238),
        "a81f7ea9bec08cdcea33a3c6bcf38d5fbc311368a27997a873a9a4f116b3ff31",
    ),
    "774240.tab": (
        CDP.format(774240),
        "6623eab36ef9e7abb104dd67100d83cdc8504fdde327da043417ecb7d4da5259",
    ),
    "774237.tab": (
        CDP.format(774237),
        "254ba50cc5a255e9b4e43de4adfccc55f32d5ada728f11983d30039ce29e7e2a",
    ),
    "w.smet": (
        ENV.format(
            "38112bee-f865-4b29-ba19-47a99ba78833",
            "3074d1dc-6083-4025-9ac4-484cfa88658b",
            "wfj_optimaldataset_v7.smet",
        ),
        "cd22c6a1bf8d4c72e8671a54bef66d0255877c155c20cbe9fffa61cbbbeaa2e0",
    ),
    "w2.smet": (
        ENV.format(
            "ba40d8dd-834e-4c6b-aad1-d38a3786aca7",
            "ff70150f-86f6-41fc-b881-703ad19d4a66",
            "wfj2_l2.smet",
        ),
        "6a3850a5fc53634683d6f6c39d8c8574bfc47f96356a858ebf2af2ca5c34c183",
    ),
}


def check(path, sha):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha:
            raise ValueError(f"Source differs from recorded version: {path}")


def verify(folder, fetch=False):
    for name, (url, sha) in SOURCES.items():
        path = folder / name
        if fetch and not path.exists():
            tmp = path.with_suffix(".part")
            with urlopen(url, timeout=120) as src, tmp.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            check(tmp, sha)
            tmp.replace(path)
        check(path, sha)


def table(path):
    with path.open() as f:
        for line in f:
            if line.strip() == "*/":
                break
        return pd.read_csv(f, sep="\t", index_col=0, parse_dates=[0])


def daily_check(hourly, daily):
    # PANGAEA swaps collector order between tables. Use calendar dates as printed.
    result = []
    for m, scale in [(1, 24), (5, 25)]:
        column = f"Runoff [kg/m**2/day] (Lysimeter, {m} m**2)"
        days = hourly[column].resample("D").sum(min_count=24)
        a = pd.DataFrame({"sum": days, "q": daily[column]}).dropna()
        for denom in sorted({24, scale}):
            residual = a["sum"] / denom - a.q
            result.append(
                {
                    "area_m2": m,
                    "days": len(a),
                    "divisor": denom,
                    "reported_mm": a.q.sum(),
                    "integrated_mm": a["sum"].sum() / denom,
                    "mean_error_mm": residual.mean(),
                    "max_error_mm": residual.abs().max(),
                    "date": residual.abs().idxmax().date(),
                }
            )
        np.testing.assert_allclose(a["sum"] / scale, a.q, rtol=1e-14)
    pd.DataFrame(result).to_csv(HERE / "units.csv", index=False, float_format="%.10g")


def col(folder):
    disk = table(folder / "774221.tab")
    snow = table(folder / "774238.tab")
    met = table(folder / "774240.tab")
    daily_check(snow, table(folder / "774237.tab"))
    # Keep gaps as missing. The timestamps in the three sources differ in coverage.
    grid = disk.asfreq("h").index
    disk, snow, met = [x.reindex(grid) for x in (disk, snow, met)]
    pd.testing.assert_series_equal(disk.iloc[:, 0], snow.iloc[:, 0], check_names=False)
    h = disk.iloc[:, 1:12].to_numpy()
    t = disk.iloc[:, 12:23].to_numpy()
    q1 = (snow.iloc[:, 2] / 24).round(1)
    q5 = (snow.iloc[:, 3] / 25).round(1)
    x = pd.DataFrame(
        {
            "depth": snow.iloc[:, 0],
            "air": met.iloc[:, 0],
            "skin": snow.iloc[:, 1],
            "rain": met.iloc[:, 3] * 3600,
            "snow": met.iloc[:, 4] * 3600,
            "sw": met.iloc[:, 6] + met.iloc[:, 7],
            "q1": q1,
            "q5": q5,
        }
    )
    x["p"] = x.rain + x.snow
    # Two collectors. Use the smaller for a joint detection only.
    x["q"] = np.minimum(q1, q5)
    return x, h, t


def smet(path):
    with path.open() as f:
        for line in f:
            if line.startswith("fields"):
                names = line.split("=")[1].split()
            if line.strip() == "[DATA]":
                break
        return pd.read_csv(
            f, sep=r"\s+", names=names, index_col=0, parse_dates=[0], na_values=-999
        )


def davos(folder):
    met = smet(folder / "w.smet")
    station = smet(folder / "w2.smet")
    start = max(station.index[0], met.index[0])
    end = min(station.index[-1], met.index[-1])
    grid = pd.date_range(start, end, freq="30min")
    met = met.reindex(grid)
    z = station.reindex(grid)
    h = z[["HTS1", "HTS2", "HTS3"]].to_numpy()
    # Temperatures in K on a 0.1 K grid. Round away Celsius subtraction noise.
    t = (z[["TS1", "TS2", "TS3"]].to_numpy() - 273.15).round(3)
    x = pd.DataFrame(
        {
            "depth": np.minimum(met.HS * 0.01, z.HS),
            "air": met.TA - 273.15,
            "skin": z.TSS - 273.15,
            "sw": met.ISWR,
            "depth_mod": met.HS * 0.01,
            "depth_station": z.HS,
            "p": met.PSUM,
            "q5": met.LYSI,
            "q": met.LYSI,
        }
    )
    return x, h, t


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True)
    verify(root, fetch=True)
