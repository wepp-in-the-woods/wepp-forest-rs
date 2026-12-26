"""Rebuild hill totals from complete same-treatment histories and sparse snow traces."""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from stage import BLACK, HERE, sha

sys.path.insert(0, str(BLACK / "spatial"))
import functools
import operator

from stocks import AREA, INDEX

WATER = {
    "P": "precip",
    "RM": "liquid",
    "Snow-Water": "swe",
    "SoilWaterTotal": "soil",
    "frozwt": "ice",
    "Dp": "deep",
    "InterceptionStorage": "carry",
}
PASS = {
    "runvol": "surface",
    "sbrunv": "lateral",
    "drrunv": "tile",
    "gwbfv": "base",
    "gwdsv": "seep",
}
TRACE = ["snow", "depth", "pending", "omitted"]
BALANCE = re.compile(
    r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
)


def calendar(basin):
    return pd.date_range(
        "1980-01-01", "2025-12-31" if basin == "blackwood" else "2003-12-31"
    )


def table(path, cols, dates):
    t = pq.ParquetFile(path).read(columns=["year", "julian", *cols], use_threads=False)
    a = {
        name: c.to_numpy().reshape(len(dates), -1)
        for name, c in zip(t.column_names, t.columns, strict=True)
    }
    assert (a.pop("year") == dates.year.to_numpy()[:, None]).all()
    assert (a.pop("julian") == dates.day_of_year.to_numpy()[:, None]).all()
    return a


def read(case, i, dates, black):
    home = case if (case / f"output/H{i}.hbp").exists() else case / "retry"
    folder = home / f"hills/{i}"
    hbp = folder / f"H{i}.hbp"
    assert hbp.samefile(home / "output" / hbp.name)
    w = table(
        folder / "interchange/H.wat.parquet",
        [*WATER, "Area", "OFE", "Irr", "Tile", "Ep", "Es", "Er", "Q", "latqcc"],
        dates,
    )
    area = w["Area"][0]
    n = len(area)
    assert (w["Area"] == area).all() and (w["OFE"] == np.arange(1, n + 1)).all()
    assert not w["Tile"].any() and not w["Irr"].any()
    if black:
        np.testing.assert_allclose(
            area, AREA.loc[AREA.hill == i, "area_m2"], atol=0.1, rtol=0
        )
    p = table(folder / "interchange/H.pass.parquet", PASS, dates)
    out = {name: p[k][:, 0] * 1000 for k, name in PASS.items()}
    out.update({name: (w[k] * area).sum(axis=1) for k, name in WATER.items()})
    out["et"] = ((w["Ep"] + w["Es"] + w["Er"]) * area).sum(axis=1)
    out["wat_surface"] = w["Q"][:, -1] * area.sum()
    out["wat_lateral"] = w["latqcc"][:, -1] * area[-1]
    swe = w["Snow-Water"]
    out["cover"] = ((swe > 0) * area).sum(axis=1)
    assert (swe >= 0).all()
    t = np.zeros((*swe.shape, 4))
    log = home / f"{i}.log"
    if log.stat().st_size:
        y, j, o, *x = np.loadtxt(log, delimiter=",", usecols=range(1, 8), ndmin=2).T
        r = (
            np.flatnonzero(dates.day_of_year == 1)[y.astype(int) - 1980]
            + j.astype(int)
            - 1
        )
        c = o.astype(int) - 1
        assert (dates.day_of_year[r] == j).all() and (c >= 0).all()
        assert (np.diff(r * n + c) > 0).all()
        t[r, c, :] = np.array(x).T * 1000
    for name, a in zip(TRACE, t.transpose(2, 0, 1), strict=True):
        out[name] = (a * area).sum(axis=1)
    gap = w["P"] - w["RM"] - t[:, :, 3] - np.diff(swe, axis=0, prepend=0.0)
    a, b = np.unravel_index(abs(gap).argmax(), gap.shape)
    err = (home / f"{i}.err").read_text()
    costs = err.splitlines()[-1].split()
    assert costs[0] == "cost"
    audit = {
        "hill": i,
        "ofes": n,
        "area": area.sum(),
        "pass_sha256": sha(hbp),
        "trial": home != case,
        "worst_day": dates[a].date(),
        "ofe": b + 1,
        "local_snow_gap": gap[a, b],
        "cpu_s": float(costs[2]) + float(costs[3]),
        "wall_s": float(costs[1]),
        "rss_kib": int(costs[4]),
    }
    for key, days, drift, peak, bound in BALANCE.findall(err):
        assert int(days) == len(dates) and abs(float(peak)) <= float(bound)
        audit[key + "_drift"] = float(drift)
        audit[key + "_peak"] = float(peak)
    if case.name.startswith("D-"):
        assert "hill_peak" in audit
    subset = INDEX if black else slice(0, 0)
    return pd.DataFrame(out, index=dates), audit, swe[subset], t[subset, :, 1] / 1000


def chunk(job):
    case, ids = job
    black = case.parent.name == "blackwood"
    dates = calendar(case.parent.name)
    total = 0
    audits = []
    swe = []
    depth = []
    for i in ids:
        x, a, s, d = read(case, i, dates, black)
        total += x
        audits.append(a)
        swe.append(s)
        depth.append(d)
    return total, audits, np.hstack(swe), np.hstack(depth)


def aggregate(case, workers):
    row = (
        pd.read_csv(HERE / "inputs.csv")
        .set_index(["basin", "mode", "case"])
        .loc[(case.parent.name, *case.name.split("-"))]
    )
    n = int(row.hills)
    with ProcessPoolExecutor(workers) as pool:
        parts = list(
            pool.map(
                chunk,
                [(case, g) for g in np.array_split(np.arange(1, n + 1), workers * 2)],
            )
        )
    data, audits, swe, depth = zip(*parts, strict=True)
    a = pd.DataFrame(functools.reduce(operator.iadd, audits, []))
    assert len(a) == n and a.hill.is_unique
    x = sum(data) / a.area.sum()
    assert np.isfinite(x).all().all()
    a.to_csv(case / "audit.csv", index=False)
    np.savez(case / "survey.npz", swe=np.hstack(swe), depth=np.hstack(depth))
    x.to_parquet(case / "land.parquet")
    print(case, a.area.sum(), a.local_snow_gap.abs().max(), flush=True)


if __name__ == "__main__":
    for case in sys.argv[2:]:
        aggregate(Path(case), int(sys.argv[1]))
