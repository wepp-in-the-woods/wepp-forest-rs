"""Check full histories when only erosion parameters or redundant IDs change."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from hills import sha

x = Path(os.environ["X"])


def inspect(i):
    profile = f"p{i}.soil.yaml"
    case = x / "E" / str(i)
    pair = x / "F" / str(i)
    for file in (
        "run.toml",
        "pmetpara.txt",
        "frost.txt",
        f"p{i}.man",
        f"p{i}.cli",
        f"p{i}.slp",
    ):
        assert sha(case / file) == sha(pair / file)
    controls = []
    for root in (case, pair):
        doc = json.loads((root / profile).read_bytes())
        for o in doc["ofes"]:
            for k in [
                "interrill_erodibility_kg_s_m4",
                "rill_erodibility_s_m",
                "critical_shear_pa",
            ]:
                del o["specialization"][k]
        controls.append(doc)
    assert controls[0] == controls[1]
    wat = Path("output/interchange/H.wat.parquet")
    assert sha(case / wat) == sha(pair / wat), i
    file = Path(f"output/interchange/H{i}.recharge.parquet")
    e, f = [pq.read_table(root / file, use_threads=False) for root in (case, pair)]
    for key in [
        "date",
        "kind",
        "surface_m3",
        "lateral_m3",
        "tile_m3",
        "bottom_drainage_m3",
    ]:
        assert e[key].equals(f[key]), (i, key)
    mass = [t["sediment_kg"].to_numpy() for t in (e, f)]
    delta = mass[0] - mass[1]
    j = np.argmax(abs(delta))
    return {
        "hill": i,
        "days": len(e),
        "start": e["date"][0].as_py(),
        "end": e["date"][-1].as_py(),
        "water_sha": sha(case / wat),
        "E_kg": mass[0].sum(),
        "F_kg": mass[1].sum(),
        "max_delta_kg": delta[j],
        "date": e["date"][j].as_py(),
    }


def rerun():
    results = []
    for arm, hills in [("repeat", [149, 793]), ("shared", [149, 790, 793])]:
        for i in hills:
            base = x / "C" / str(i)
            trial = x / arm / str(i)

            def payload(d):
                folder = d / "output"
                return {
                    str(p.relative_to(folder)): sha(p)
                    for p in folder.rglob("*")
                    if p.is_file()
                }

            assert payload(base) == payload(trial), (i, arm)
            man = f"p{i}.man"
            assert (sha(base / man) == sha(trial / man)) == (arm == "repeat")
            results.append(
                {
                    "arm": arm,
                    "hill": i,
                    "management": sha(trial / man),
                    "original": sha(base / man),
                    "files": len(payload(base)),
                    "hbp": sha(base / "pass.hbp"),
                }
            )
    pd.DataFrame(results).to_csv(x / "repeat.csv", index=False)


if __name__ == "__main__":
    rerun()
    with ThreadPoolExecutor(max_workers=4) as pool:
        data = list(pool.map(inspect, range(1, 865)))
    pd.DataFrame(data).to_csv(x / "isolation.csv", index=False)
