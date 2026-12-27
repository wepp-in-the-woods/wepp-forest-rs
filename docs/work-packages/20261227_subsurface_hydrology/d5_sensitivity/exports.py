"""Read original PASS, WAT and HBP from each simulation. Cache only in scratch."""

import io
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from impact_runs import ALT, BASE, cases, digest, key, sha
from inspect_planes import audit
from measure import read
from sync_reduce import geometry, records

MANIFEST = pd.read_csv(BASE / "d5_sync/manifest.csv").set_index("path")
FLUX = ["surface", "lateral", "base", "et", "delivery"]


def paths(basin):
    return pd.date_range(
        "1980-01-01", "2003-12-31" if basin == "cedar" else "2025-12-31"
    )


def series(folder, reader, basin, n):
    days = paths(basin)
    water = read(
        folder / "interchange/H.wat.parquet",
        [
            "OFE",
            "Area",
            "Ep",
            "Er",
            "Es",
            "RM",
            "Snow-Water",
            "frozwt",
            "SoilWaterTotal",
            "ProfileWPStore",
        ],
        days,
    )
    assert (water["OFE"] == np.arange(1, n + 1)).all()
    area = water["Area"][0].astype(float)
    assert (water["Area"] == 12800 / n).all()
    x = pd.DataFrame(index=days)
    for name, val in [
        ("et", water["Ep"] + water["Er"] + water["Es"]),
        ("liquid", water["RM"]),
        ("swe", water["Snow-Water"]),
        ("ice", water["frozwt"]),
        ("stock", water["SoilWaterTotal"] - water["ProfileWPStore"]),
    ]:
        x[name] = (val * area).sum(axis=1) / area.sum()
    q = read(folder / "interchange/H.pass.parquet", ["runvol", "sbrunv", "gwbfv"], days)
    for name, field in zip(FLUX[:3], ["runvol", "sbrunv", "gwbfv"]):
        assert q[field].shape == (len(days), 1)
        x[name] = q[field][:, 0].astype(float) * 1000 / area.sum()
    x["delivery"] = x.surface + x.lateral + x.base
    y = pd.read_csv(
        io.BytesIO(subprocess.check_output([reader, folder / "H1.hbp"]))
    ).pivot(index=["year", "julian"], columns="hour", values="surface_m3")
    ix = pd.MultiIndex.from_arrays([days.year, days.day_of_year])
    assert y.columns.tolist() == list(range(1, 25)) and y.index.isin(ix).all()
    y = y.reindex(ix, fill_value=0).to_numpy() / 12.8
    assert (y >= 0).all() and np.isfinite(x).all().all()
    np.testing.assert_allclose(y.sum(axis=1), x.surface, rtol=2e-7, atol=1e-8)
    x["peak"] = y.max(axis=1)
    x["hour"] = y.argmax(axis=1) + 1
    x["moment"] = y @ (np.arange(24) + 0.5)
    return x


def hashes(root):
    folder = root / "hills/1"
    return dict(
        deck=digest(root),
        spec=(root / "sync").read_text().strip(),
        hbp=sha(folder / "H1.hbp"),
        wat=sha(folder / "interchange/H.wat.parquet"),
        **{"pass": sha(folder / "interchange/H.pass.parquet")},
    )


def ledgers(root, days, k):
    rows = records(root)
    checks = {}
    for row in rows:
        if row.startswith(b"balance="):
            name, count, drift, peak, bound = (
                s.split("=")[1] for s in row.decode().split()[:5]
            )
            assert int(count) == len(days) and abs(float(peak)) <= float(bound)
            checks[name] = float(drift)
    assert set(checks) == {"surface", "soil", "link", "lateral", "hill"}
    (sync,) = [r for r in rows if r.startswith(b"SYNC,")]
    _, flag, steps, c = sync.split(b",")
    assert flag == b"true" and int(steps) == k and 0 < float(c) <= 0.5
    wall, user, system, rss = map(float, rows[-1].split()[1:])
    return {
        "hill_drift_m3": checks["hill"],
        "max_kh_dt": float(c),
        "wall_s": wall,
        "cpu_s": user + system,
        "rss_kib": rss,
    }


def validate_geometry(root, basin, label, n):
    cells = [[] for _ in range(n)]
    for row in geometry(root):
        _, i, j, dz, *props = row.split(b",")
        col = cells[int(i)]
        assert len(col) == int(j)
        col.append((float(dz), *props))
    half = n // 2
    a, b = cells[0], cells[half]
    assert a != b and cells == [a] * half + [b] * half
    up, down = [0.1 + sum(r[0] for r in col) for col in (a, b)]
    deep, step, other = {"blackwood": (0.97, 0.58, 0.58), "cedar": (1.60, 0.94, 1.56)}[
        basin
    ]
    expected = [deep, step if label.startswith("depth") else other]
    if label.endswith("up"):
        expected.reverse()
    np.testing.assert_allclose([up, down], expected, rtol=4 * np.finfo(np.float32).eps)
    return {"upper_m": up, "lower_m": down}


def collect(args):
    work, archive, case = args
    basin, label, k, n = case
    name = key(*case)
    old = label == "integrated"
    root = (archive if old else work) / name
    row = hashes(root)
    if old:
        assert row == MANIFEST.loc[name, list(row)].to_dict(), name
    else:
        assert row["deck"] == digest(work / "input" / name)
        row.update(validate_geometry(root, *case[:2], n))
        row.update(ledgers(root, paths(basin), k))
        row.update(audit(root, n, k, 0.5, "D"))
        assert row["column_hours"] == 4 * 24 * n and row["strips"] == 160
    x = series(root / "hills/1", work / "hours", basin, n)
    if old:
        prev = pd.read_parquet(root / "summary.parquet")
        assert x.index.equals(prev.index)
        np.testing.assert_array_equal(x[FLUX], prev[FLUX])
    dst = work / "cache" / name
    dst.parent.mkdir(exist_ok=True, parents=True)
    x.to_parquet(dst)
    print(name, flush=True)
    return dict(path=name, **row)


def uniform():
    for basin in ALT:
        for k in (8, 16, 32):
            for n in (40, 80, 160):
                yield basin, "integrated", k, n
        yield basin, "integrated", 60, 160


if __name__ == "__main__":
    work, archive = map(Path, sys.argv[1:3])
    assert sys.argv[3] in ("archive", "planes")
    old = sys.argv[3] == "archive"
    with ProcessPoolExecutor(5) as pool:
        rows = list(
            pool.map(
                collect, ((work, archive, c) for c in (uniform() if old else cases()))
            )
        )
    pd.DataFrame(rows).to_csv(
        work / ("archive.csv" if old else "manifest.csv"), index=False
    )
