"""Extract complete matched hillslope histories. Do not route a subset."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run import IDS, N5

sys.path.insert(0, str(N5))
from hills import calendar, read, table

ARMS = ["archive", "active", "no_rain", "raw", "source"]


def collect(job):
    archive, work, basin, mode, arm = job
    old = arm == "archive" or (basin == "cedar" and arm == "active")
    case = (
        archive / basin / (mode + "-both") if old else work / basin / (mode + "-" + arm)
    )
    dest = work / "daily" / basin / (mode + "-" + arm)
    dest.mkdir(parents=True, exist_ok=True)
    index = pd.read_csv(
        archive / basin / (mode + "-both") / "audit.csv", index_col="hill"
    )
    dates = calendar(basin)
    total = 0
    audits = []
    swe = []
    depth = []
    series = []
    for i in IDS[basin]:
        path = case / f"hills/{i}"
        if not old:
            linked = case / f"output/H{i}.hbp"
            linked.parent.mkdir(exist_ok=True)
            if not linked.exists():
                linked.hardlink_to(path / linked.name)
        x, a, s, d = read(case, i, dates, basin == "blackwood")
        np.testing.assert_allclose(a["area"], index.loc[i, "area"], rtol=1e-10)
        if old:
            assert a["pass_sha256"] == index.loc[i, "pass_sha256"]
        if mode == "D":
            assert all(
                z + "_peak" in a for z in ("surface", "soil", "link", "lateral", "hill")
            )
        folder = path / "interchange"
        soil = table(folder / "H.soil.parquet", ["Keff", "OFE"], dates)
        area = table(folder / "H.wat.parquet", ["Area", "OFE"], dates)
        assert (area["OFE"] == soil["OFE"]).all()
        x["keff"] = (area["Area"] * soil["Keff"]).sum(axis=1)
        x["fast"] = x.surface + x.lateral
        x["delivery"] = x.fast + x.base
        total += x
        audits.append(a)
        swe.append(s)
        depth.append(d)
        series.append(x.delivery.to_numpy() / a["area"])
    audit = pd.DataFrame(audits)
    z = total / audit.area.sum()
    assert (
        np.isfinite(z).all().all()
        and not z[["tile", "seep", "omitted"]].to_numpy().any()
    )
    z["ds"] = z.soil.diff()
    z["dswe"] = z.swe.diff().fillna(z.swe)
    z["snow_gap"] = z.precip - z.liquid - z.dswe
    z["land_remainder"] = z.liquid - z.ds - z.carry.diff() - z.et - z.deep - z.fast
    z["pass_gap"] = z.fast - z.wat_surface - z.wat_lateral
    z.to_parquet(dest / "land.parquet")
    audit.to_csv(dest / "audit.csv", index=False)
    np.savez(
        dest / "states.npz",
        swe=np.hstack(swe),
        depth=np.hstack(depth),
        delivery=np.vstack(series),
    )
    print(dest, len(audits), audit.ofes.sum(), audit.area.sum(), flush=True)


if __name__ == "__main__":
    archive, work = map(Path, sys.argv[1:3])
    jobs = [(archive, work, b, m, a) for b in IDS for m in ["D", "S"] for a in ARMS]
    with ProcessPoolExecutor(int(sys.argv[3])) as pool:
        list(pool.map(collect, jobs))
