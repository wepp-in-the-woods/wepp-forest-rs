"""Compare whole histories across one factor at a time."""

import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from planes_run import PLANES, expand, home, jobs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d2"))
from tempfile import TemporaryDirectory

from check import pct, regroup
from expand import SIDECARS, digest
from measure import PERIODS, load, read


def repeat(root, work, j):
    other = home(work, (*j[:-1], True))
    assert digest(root) == digest(other)

    def trace(p):
        h = hashlib.sha256()
        with (p / "1.err").open("rb") as f:
            for s in f:
                if s.startswith((b"ROOT,", b"W,", b"P,", b"G,", b"K,", b"F,")):
                    h.update(s)
        return h.hexdigest()

    for path in ["H1.hbp", "interchange/H.wat.parquet", "interchange/H.pass.parquet"]:
        assert (root / "hills/1" / path).read_bytes() == (
            other / "hills/1" / path
        ).read_bytes()
    key = trace(root)
    assert key == trace(other)
    return key


def groups(root, work, j, dates, et):
    b, _t, _n, m, count, _ = j
    key = repeat(root, work, j)
    area = np.full(count, 12800 / count)
    result = []
    last = 2002 if b == "cedar" else 2025

    def periods(a):
        x = pd.Series(a, index=dates)
        annual = x.groupby(dates.year).sum()
        summer = x.loc[dates.month.isin([7, 8, 9])]
        return [
            x.sum(),
            x.loc["1982" : str(last)].sum(),
            *annual,
            *summer.groupby(summer.index.year).sum(),
        ]

    ref = periods(et.mean(axis=1))
    for k in [1, 2, 4, 10, 20, 40, "unequal"]:
        with TemporaryDirectory(dir=work) as tmp:
            base = Path(tmp)
            old = PLANES / b / f"{m}-room-{4 if k == 'unequal' else k}"
            if k == "unequal":
                src = base / "unequal"
                runs = src / "runs"
                runs.mkdir(parents=True)
                for name in SIDECARS:
                    (src / name).symlink_to(old / name)
                for path in (old / "runs").iterdir():
                    if path.suffix != ".slp":
                        (runs / path.name).symlink_to(path)
                lines = (old / "runs/p1.slp").read_text().splitlines()
                lengths = [1.25, 18.75, 5.5, 54.5]
                lines[3::2] = [f"2 {x}" for x in lengths]
                (runs / "p1.slp").write_text("\n".join(lines) + "\n")
                old = src
            else:
                lengths = [80 / k] * k
            shares = expand(old, base / "cells", 2)
            assert digest(base / "cells") == digest(root)
            np.testing.assert_allclose(shares @ area, np.array(lengths) * 160)
            trial = periods(regroup(et, area, shares))
            gaps = [pct(x, y) for x, y in zip(trial, ref, strict=True)]
            assert max(gaps) <= 0.1
            years = len(dates.year.unique())
            result.append(
                [
                    b,
                    m,
                    k,
                    *gaps[:2],
                    max(gaps[2 : 2 + years]),
                    max(gaps[2 + years :]),
                    max(abs(np.subtract(trial, ref))),
                    key,
                ]
            )
    return result


def audit(root, count, n, t, m):
    # Independent balances before and after ET. In a uniform plane, each
    # layer has a matching interval in the next column.
    steps = {}
    grid = []
    balances = []
    with (root / "1.err").open("rb") as f:
        first = next(f)
        if m == "D":
            assert f" target_m={t} ".encode() in first
        for line in f:
            if line.startswith(b"GRID,"):
                grid.append(list(map(float, line.split(b",")[1:])))
            if line.startswith(b"balance="):
                balances.append(line.decode().strip().split())
            if line[:2] not in (b"W,", b"K,", b"P,", b"G,", b"F,"):
                continue
            code, y, j, i, h, values = line.split(b",", 5)
            steps.setdefault((int(y), int(j), int(h), int(i)), {})[code] = (
                np.fromstring(values, sep=",")
            )
    assert len(grid) == count
    assert all(
        x == 80 / count and z == n and (m == "S" or c == x / t) for x, c, z in grid
    )
    col = []
    links = []
    for (y, j, h, i), r in sorted(steps.items()):
        w, k, p, g, f = (r[a] for a in (b"W", b"K", b"P", b"G", b"F"))
        area = w[0]
        raw = w[3::5]
        close, draw = f[2:].reshape(-1, 2).T
        assert min(raw.min(), close.min(), draw.min(), p[0], f[1]) >= 0
        if i == 1:
            credit = 0.0
        else:
            prev = steps[y, j, h, i - 1]
            credit = prev[b"W"][0] * prev[b"F"][0]
        links.append(credit - w[2])
        col.append((raw.sum() + k[0] - draw.sum() - p[0] - p[1:].sum()) * area + credit)
        col.append((g[2:].sum() - close.sum() - f[1]) * area)
        scale = (
            raw.sum() + abs(k[0]) + close.sum() + w[3 + 4 :: 5].sum()
        ) * area + credit
        eps = np.finfo(float if m == "D" else np.float32).eps
        assert abs(links[-1]) <= eps * (3 * len(raw) + 3) * scale
        assert (
            max(map(abs, col[-2:]))
            <= eps * (32 * (n if m == "D" else 1) + 8 * len(raw)) * scale
        )
    drift = [float(x[2].split("=")[1]) for x in balances]
    return {
        "strips": sum(x[1] for x in grid) if m == "D" else None,
        "column_hours": len(steps),
        "worst_link": max(links, key=abs),
        "worst_col": max(col, key=abs),
        "drift_col": sum(col),
        "largest_drift": max(drift, key=abs, default=None),
    }


def one(task):
    work, j = task
    b, t, n, m, count, _ = j
    root = home(work, j)
    label = str(root.relative_to(work))
    print(label, flush=True)
    meta = {
        "run": label,
        "basin": b,
        "mode": m,
        "steps": n,
        "soil_m": 80 / count,
        "target": t if m == "D" else 0,
        "deck": digest(root),
    }
    r = {"basin": b, "hill": "1", "soil_cells": count, "mode": m}
    x, events, _, timing = load(root, r, work)
    meta.update(timing)
    meta.update(audit(root, count, n, t, m))
    x.to_parquet(root / "summary.parquet")
    last = 2002 if b == "cedar" else 2025
    use = x.loc["1982" : str(last)]
    years = last - 1981
    jas = (
        (x.index.year >= 1982) & (x.index.year <= last) & x.index.month.isin([7, 8, 9])
    )
    for c in [
        "surface",
        "lateral",
        "base",
        "delivery",
        "et",
        "basal",
        "uptake",
        "liquid",
    ]:
        meta[c] = use[c].sum() / years
    w = read(
        root / "hills/1/interchange/H.wat.parquet",
        ["SoilWaterTotal", "ProfileWPStore", "Ep", "Es", "Er"],
        x.index,
    )
    et = sum(w[c].astype(float) for c in ["Ep", "Es", "Er"])
    soil = w["SoilWaterTotal"].astype(float) - w["ProfileWPStore"]
    for i, a in enumerate(np.split(soil[jas], 4, axis=1)):
        meta[f"stock_{20 * i}"] = a.mean()
    meta["jas_et"] = et[jas].mean(axis=1).sum() / years
    reg = groups(root, work, j, x.index, et) if t == 2 and count == 40 else []
    storms = []
    for start, end in PERIODS[b]:
        event = x.loc[start:end]
        before = pd.Timestamp(start) - pd.Timedelta(days=1)
        a = {
            "run": label,
            "date": start,
            "opening": x.loc[before, "soil"],
            "closing": event.soil.iloc[-1],
            "sept": x.loc[f"{before.year}-09-30", "soil"],
            "dec_lat": x.loc["1996-12"].lateral.sum() if b == "blackwood" else None,
        }
        for c, vals in zip(["surface", "lateral"], events[start].T):
            np.testing.assert_allclose(
                vals.reshape(-1, 24).sum(axis=1),
                event[c],
                rtol=(32 if m == "S" else 5) * np.finfo(np.float32).eps,
                atol=24e-6 / 12800,
            )
            a[c] = vals.sum()
            a[c + "_h"] = (
                np.average(np.arange(len(vals)) + 0.5, weights=vals)
                if vals.sum() > 0
                else None
            )
            a[c + "_peak"] = vals.max()
        a["delivery"] = event.delivery.sum()
        storms.append(a)
    return meta, storms, reg


def main(work):
    tasks = [(work, j) for j in jobs() if not j[-1]]
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(one, tasks))
    pd.DataFrame([r[0] for r in results]).to_csv(
        work / "planes.csv", index=False, float_format="%.12g"
    )
    pd.DataFrame([s for r in results for s in r[1]]).to_csv(
        work / "storms.csv", index=False, float_format="%.12g"
    )
    pd.DataFrame(
        [s for r in results for s in r[2]],
        columns=[
            "basin",
            "mode",
            "group",
            "full_pct",
            "evaluation_pct",
            "annual_pct",
            "jas_pct",
            "max_mm",
            "trace_sha256",
        ],
    ).to_csv(work / "regroup.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
