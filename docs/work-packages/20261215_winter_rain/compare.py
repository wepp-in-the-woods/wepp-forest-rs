"""Match production daily output by OFE, calendar year and Julian day."""
import csv
import datetime
from pathlib import Path
import shutil
import subprocess
import sys
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

package = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
inventory = list(csv.DictReader((package.parents[2] / "diagnostics/hillslopes/inventory.csv").open()))
keys = ["ofe", "year", "day"]
fields = ["liquid_input_mm", "snow_water_mm", "runoff_mm", "sed_leave_kg_m"]


def native(i, lane, source, row):
    folder = root / "native" / lane / str(i)
    if len(sys.argv) > 2:
        binary = Path(sys.argv[2 if lane == "parent" else 3]).resolve()
        shutil.copytree(source / "runs", folder / "runs")
        (folder / "output").mkdir()
        deck = folder / "runs" / Path(row["run"]).name
        env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
        if row["wq_config"]:
            env.update(WEPP_WQ_CONFIG=str(deck.parent / row["wq_config"]),
                       WEPP_WQ_BUDGET_FILE=str(folder / "ledger.csv"))
        with deck.open() as card, (folder / "log").open("w") as log:
            subprocess.run([binary], stdin=card, stdout=log, stderr=subprocess.STDOUT,
                           check=True, cwd=deck.parent, env=env, timeout=300)
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (folder / "log").read_text()
    wat = next((folder / "output").glob("*.wat.dat"))
    with wat.open() as f:
        skip = next(k for k, line in enumerate(f) if line.split() and line.split()[0].isdigit())
    x = pd.read_csv(wat, sep=r"\s+", skiprows=skip, header=None, usecols=[0, 1, 2, 4, 5, 15])
    x.columns = ["ofe", "day", "year", "liquid_input_mm", "runoff_mm", "snow_water_mm"]
    x = x.set_index(keys, verify_integrity=True)
    exports = {}
    with next((folder / "output").glob("*.element.dat")).open() as stream:
        for line in stream:
            a = line.split()
            if not a or not a[0].isdigit():
                continue
            ofe, d, m, y = map(int, a[:4])
            year = int(row["first_year"]) + y - 1
            j = datetime.date(year, m, d).timetuple().tm_yday
            key = (ofe, year, j)
            assert key not in exports and key in x.index
            exports[key] = float(a[23])
    x["sed_leave_kg_m"] = pd.Series(exports, dtype=float).reindex(x.index, fill_value=0.)
    return x[fields]


def compare(i):
    row = inventory[i - 1]
    n = int(row["ofes"])
    frames = {}
    for lane in ("parent", "final"):
        source = root / "all" / lane / str(i)
        x = pd.read_csv(source / "daily.csv")
        x["year"] = x.simulation_year + int(row["first_year"]) - 1
        x["day"] = x.julian_day
        frames[lane] = x.set_index(keys, verify_integrity=True)[fields]
        frames["f_" + lane] = native(i, lane, source, row)
    results = []
    for label, a, b in [("Forest", "f_parent", "f_final"), ("Rust", "parent", "final"),
                         ("Parent_Forest_vs_Rust", "f_parent", "parent"),
                         ("Forest_vs_Rust", "f_final", "final")]:
        left, right = frames[a], frames[b]
        assert left.index.difference(right.index).empty and len(left) == len(right)
        right = right.reindex(left.index)
        assert np.isfinite(left.values).all() and np.isfinite(right.values).all()
        for field in fields:
            diff = (right[field] - left[field]).abs()
            key = diff.idxmax()
            # Stocks end at the final day. Fluxes sum over all days at the outlet.
            def period(x):
                series = x[field].loc[n].sort_index()
                return series.iloc[-1] if field == "snow_water_mm" else series.sum()
            results.append([i, label, n, len(left), field, *key, left.at[key, field],
                            right.at[key, field], diff.max(), period(left), period(right)])
    return results


if __name__ == "__main__":
    ids = list(map(int, (root / "all" / "changed.txt").read_text().split()))
    with ProcessPoolExecutor(10) as pool, (root / "impact.csv").open("w") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("id comparison ofes rows field ofe year julian left right max_abs outlet_left outlet_right".split())
        for results in pool.map(compare, ids):
            writer.writerows(results)
