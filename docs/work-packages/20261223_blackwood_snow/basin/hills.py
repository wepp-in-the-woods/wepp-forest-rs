"""Audit a completed candidate hill batch and extract the S12 water ledger and snow fields."""

import argparse
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
S12 = HERE.parents[1] / "20261223_blackwood_diagnosis"
sys.path[:0] = [str(HERE.parent), str(S12 / "spring")]
from balance.extract import snow_fields
from extract import COLUMNS, DATES, read
from spatial.stocks import AREA, INDEX, MODES

PHASE = b'precipitation_phase = "harder_pomeroy_hourly"\n'
SITES = {149, 195, 210, 417}
AREA_M2 = AREA.area_m2.sum()


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def matched(control, case):
    names = {f.name for f in control.iterdir()}
    assert len(names) == 3015 and names == {f.name for f in case.iterdir()}
    digest = hashlib.sha256()
    for name in sorted(names):
        old = (control / name).read_bytes()
        selected = name.endswith(".run.toml") or name == "width.toml"
        new = (case / name).read_bytes()
        assert new.count(PHASE) == int(selected) and new.replace(PHASE, b"") == old, (
            name
        )
        digest.update(name.encode() + b"\0" + hashlib.sha256(new).digest())
    return digest.hexdigest()


def subset(job):
    root, ids, manifest, mode, dest = job
    total = np.zeros((len(DATES), len(COLUMNS) + 1))
    stocks, depths, checks = [], [], []
    for hill in ids:
        folder = root / f"hills/{hill}"
        assert sha(root / f"runs/p{hill}.run.toml") == manifest.at[hill, "deck_sha256"]
        file = folder / f"H{hill}.hbp"
        assert file.samefile(root / "output" / file.name)
        raw = file.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == manifest.at[hill, "hbp_sha256"]
        # S12 read() validates OFE, area and calendar order for both WAT and PASS.
        water, area = read(root, hill, "s7")
        np.testing.assert_allclose(
            area, AREA.loc[AREA.hill == hill, "area_m2"], atol=0.1, rtol=0
        )
        n = len(area)
        total[:, :-1] += water
        fields = pq.ParquetFile(folder / "interchange/H.wat.parquet").read(
            columns=["Snow-Water", "P", "RM", "InterceptionStorage"], use_threads=False
        )
        swe, precip, liquid, carry = [
            col.to_numpy().astype(float).reshape(-1, n) for col in fields.columns
        ]
        total[:, -1] += (carry * area).sum(axis=1) / 1000
        depth, density = (
            snow_fields(raw, n).reshape(len(DATES), n, 2).transpose(2, 0, 1)
        )
        assert (swe >= 0).all() and (depth >= 0).all()
        # Same WAT publication and half-nanometre pass bound as the S13 depth check.
        u = np.finfo(np.float32).eps.item() / 2
        diff = abs(depth * density - swe)
        assert (diff <= (1 / (1 - u) ** 3 - 1) * swe + 0.5e-9 * density).all(), hill
        stocks.append(swe[INDEX])
        depths.append(depth[INDEX])
        gap = precip[1:] - liquid[1:] - np.diff(swe, axis=0)
        i, j = np.unravel_index(np.abs(gap).argmax(), gap.shape)
        checks.append(
            {
                "mode": mode,
                "hill": hill,
                "ofes": n,
                "date": DATES[i + 1].date(),
                "ofe": j + 1,
                "opening": swe[i, j],
                "precip": precip[i + 1, j],
                "liquid": liquid[i + 1, j],
                "closing": swe[i + 1, j],
                "residual": gap[i, j],
                "max_depth_swe_diff": diff.max(),
            }
        )
        if hill in SITES:
            site = pd.DataFrame(index=DATES)
            for key, field in [
                ("swe", swe),
                ("depth", depth),
                ("rm", liquid),
                ("p", precip),
            ]:
                site[key] = (field * area).sum(axis=1) / area.sum()
            site.to_csv(dest / f"{mode}{hill}.csv", index_label="date")
    return total, np.hstack(stocks), np.hstack(depths), checks


def aggregate(work, archive, mode, workers, match_inputs=matched):
    name = MODES[mode]
    root = work / "full" / name
    dest = work / "analysis"
    dest.mkdir(exist_ok=True)
    assert sha(work / "full/model") == (root / "model.sha256").read_text().strip()
    inputs = match_inputs(archive / "P25/full" / name / "runs", root / "runs")
    manifest = pd.read_csv(root / "passes.csv").set_index("hill").sort_index()
    assert manifest.index.tolist() == list(range(1, 602))
    ids = range(1, 602)
    jobs = [(root, ids[i : i + 10], manifest, mode, dest) for i in range(0, 601, 10)]
    total = np.zeros((len(DATES), len(COLUMNS) + 1))
    stock, depth, checks = [], [], []
    with ProcessPoolExecutor(workers) as pool:
        for water, swe, z, residuals in pool.map(subset, jobs):
            total += water
            stock.append(swe)
            depth.append(z)
            checks.extend(residuals)
    assert np.isfinite(total).all()
    daily = pd.DataFrame(
        total / (AREA_M2 / 1000), columns=[*COLUMNS, "carry"], index=DATES
    )
    daily["delivery"] = daily[["surface", "lateral", "tile", "base"]].sum(axis=1)
    daily.to_csv(dest / f"{mode}.csv", index_label="date")
    stocks = np.hstack(stock)
    assert stocks.shape == (len(INDEX), len(AREA))
    np.savez_compressed(dest / f"{mode}.npz", swe=stocks, depth=np.hstack(depth))
    pd.DataFrame(checks).set_index("hill").join(
        manifest.drop(columns="seconds")
    ).to_csv(dest / f"{mode}-checks.csv", float_format="%.12g")
    (dest / f"{mode}-inputs.sha256").write_text(inputs + "\n")
    print(
        name,
        "verified",
        len(manifest),
        "passes and",
        len(AREA) * len(DATES),
        "OFE-days",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("archive", type=Path)
    p.add_argument("mode", choices=["D", "S"])
    p.add_argument("--workers", type=int, default=6)
    args = p.parse_args()
    aggregate(args.work, args.archive, args.mode, args.workers)
