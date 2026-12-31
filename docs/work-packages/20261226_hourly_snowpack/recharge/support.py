"""Cross-check nominal, staged and effective conductivities and storage in both basins."""

import hashlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from basin import HERE, mean, save


def extract(job):
    root, i, dates = job
    rows = (
        (root / f"runs/p{i}.sol")
        .read_text()
        .split("Any comments:")[1]
        .strip()
        .splitlines()
    )
    count, flag = map(int, rows.pop(0).split())
    assert flag == int(root.parent.name == "cedar")
    raw = []
    for j in range(count):
        n = int(rows.pop(0).split("'")[4].split()[0])
        raw.append((float(rows[n - 1].split()[0]), float(rows[0].split()[2])))
        rows = rows[n + 1 :]
    path = root / f"hills/{i}/interchange"

    def table(k, cols):
        t = pq.ParquetFile(path / f"H.{k}.parquet").read(
            columns=["year", "julian", "OFE", *cols], use_threads=False
        )
        return {
            field: t[field].to_numpy().reshape(-1, count) for field in t.column_names
        }

    w = table(
        "wat", ["Area", "RM", "SoilWaterTotal", "ProfileDepth", "ProfilePorosityCap"]
    )
    s = table("soil", ["Keff"])
    result = []
    for date in dates:
        j = (date - pd.Timestamp("1980-01-01")).days
        for x in [w, s]:
            assert (x["year"][j] == date.year).all() and (
                x["julian"][j] == date.day_of_year
            ).all()
            assert (x["OFE"][j] == np.arange(1, count + 1)).all()
        for o, (depth, top) in enumerate(raw):
            result.append(
                {
                    "date": date,
                    "area": w["Area"][j, o],
                    "flag": flag,
                    "top": top,
                    "keff": s["Keff"][j, o],
                    "depth": depth,
                    "profile": w["ProfileDepth"][j, o],
                    "capacity": w["ProfilePorosityCap"][j, o],
                    "soil0": w["SoilWaterTotal"][j - 1, o],
                    "liquid": w["RM"][j, o],
                }
            )
    return result


def contrast(archive, work, out, workers):
    records = []
    for basin, n in [("cedar", 864), ("blackwood", 601)]:
        case = archive / basin / "D-both"
        x = pd.read_parquet(case / "all.parquet")
        obs = pd.read_csv(
            HERE.parent / f"n5/{basin}.csv", index_col="date", parse_dates=True
        )
        dates = x.loc["1995-01-01":"2003-09-29"].liquid.nlargest(2).index
        if basin == "cedar":
            dates = dates.append(pd.DatetimeIndex(["1994-10-27"]))
        with ProcessPoolExecutor(workers) as pool:
            t = pd.DataFrame(
                [
                    r
                    for part in pool.map(
                        extract,
                        [(case, i, dates) for i in range(1, n + 1)],
                        chunksize=8,
                    )
                    for r in part
                ]
            )
        for date, g in t.groupby("date"):
            m = mean(g)
            a = x.loc[date]
            np.testing.assert_allclose(
                [m.liquid, m.soil0],
                [a.liquid, x.soil.shift().loc[date]],
                atol=1e-6,
                rtol=0,
            )
            records.append(
                dict(
                    basin=basin,
                    date=date.date(),
                    ofes=len(g),
                    **m.drop("area").to_dict(),
                    delta_soil=a.soil - m.soil0,
                    surface=a.surface,
                    lateral=a.lateral,
                    opening_swe=x.swe.shift().loc[date],
                    delta_swe=x.swe.diff().loc[date],
                    obs=obs.obs.loc[date],
                    estimated=int(obs.estimated.loc[date]),
                    q=a.q,
                )
            )
    save(out, "contrast", records)


def provenance(work, out, source):
    t = pd.read_parquet(work / "ofes.parquet")
    rows = []
    for file, g in t[t.year == 1994].groupby("source_file"):
        name = file.split("-")[0]
        migration = source / (file + ".sol")
        migrated = migration.read_text()
        ks = float(
            migrated.split("Any comments:")[1].strip().splitlines()[2].split()[2]
        )
        assert (g.top_ks == ks).all()
        replacement = re.findall(r"avke -> (\S+)", migrated)
        if replacement:
            assert float(replacement[0]) == ks
        if file.endswith("-forest"):
            assert replacement == ["100"]
        path = source / (name + ".sol")
        lines = path.read_text().split("Any comments:")[1].strip().splitlines()
        original = float(lines[2].split()[2])
        rows.append(
            {
                "map_unit": name,
                "source": file,
                "ofes": len(g),
                "avke": replacement[0] if replacement else None,
                "migrated_sha256": hashlib.sha256(migration.read_bytes()).hexdigest(),
                "area": g.area.sum(),
                "original_ks": original,
                "staged_ks": mean(g).top_ks,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    save(out, "sources", rows)


if __name__ == "__main__":
    archive, work, out, source = map(Path, sys.argv[1:5])
    provenance(work, out, source)
    contrast(archive, work, out, int(sys.argv[5]))
