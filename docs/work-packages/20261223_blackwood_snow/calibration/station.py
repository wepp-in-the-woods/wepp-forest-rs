"""Manual, isolated winter histories for Blackwood's constant-cover station hills."""

import argparse
import itertools
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from run import BOUNDS, CONTROLS, HERE, MODES

sys.path.insert(0, str(HERE.parent / "basin"))
from partition import DATES, SITES, build

# Equal local station weight. Average the two low-elevation pair scores
# within each station. Keep the more distant CSS Lab for transfer checks.
PAIRS = {149: (848, 809), 195: (848, 809), 210: (784,), 417: (724,)}
START = DATES.get_loc("1982-10-01")
END = DATES.get_loc("2025-09-30") + 1


def fields(root, hill):
    folder = root / f"hills/{hill}/interchange"

    def read(name, columns):
        return pq.ParquetFile(folder / f"H.{name}.parquet").read(
            columns=columns, use_threads=False
        )

    t = read("wat", ["Area", "Snow-Water"])
    area = t["Area"].to_numpy().reshape(len(DATES), -1)[0].astype(float)
    cover = read("element", ["Cancov"])["Cancov"].to_numpy().reshape(-1, len(area))
    assert (cover == cover[0]).all()
    return area, cover[0] / 100, t["Snow-Water"].to_numpy()


def invoke(probe, root, hill, mode, rule):
    area, cover, _ = fields(root, hill)
    return subprocess.Popen(
        [probe, root / f"runs/p{hill}", rule, mode, *map(str, cover)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ), area


def history(proc, area, value):
    proc.stdin.write(f"{value}\n".encode())
    proc.stdin.flush()
    count = len(area) * len(DATES)
    response = proc.stdout.read(4 * (count + 1))
    assert len(response) == 4 * (count + 1)
    arr = np.frombuffer(response, "<f4")
    return arr[:-1].reshape(len(area), len(DATES)).T, float(arr[-1])


def verify(probe, archive, hp):
    for hill in sorted(SITES):
        for mode, folder in MODES.items():
            base = archive / "P25/full" / folder
            for rule, x in CONTROLS.items():
                reference = base if rule == "RST" else hp / "full" / folder
                proc, area = invoke(probe, base, hill, mode, rule)
                with proc:
                    actual, _ = history(proc, area, x)
                    proc.stdin.close()
                expected = fields(reference, hill)[2].reshape(actual.shape)
                np.testing.assert_array_equal(actual, expected)
                assert proc.returncode == 0
        print("All OFE-day SWE controls matched", hill, flush=True)


def observations(scratch):
    df = pd.read_csv(
        scratch / "snow/daily.csv",
        usecols=["site", "hill", "date", "obs_swe"],
        parse_dates=["date"],
    )
    out = {}
    for hill, sites in PAIRS.items():
        for station in sites:
            t = (
                df[(df.site == station) & (df.hill == hill)]
                .set_index("date")
                .loc["1982-10-01":"2025-09-30"]
            )
            assert t.index.equals(DATES[START:END]) and t.obs_swe.notna().all()
            out[station] = t.obs_swe.to_numpy()
    return out


def job(spec):
    probe, root, hill, mode, rule, points, limit, obs = spec
    proc, area = invoke(probe, root, hill, mode, rule)
    with proc:
        rows = []
        values = list(points)
        for x in values:
            water, nxt = history(proc, area, x)
            swe = (water[START:END] * area).sum(axis=1) / area.sum()
            row = [x]
            mu = swe.mean()
            dx = swe - mu
            ss = (dx * dx).sum()
            for site in PAIRS[hill]:
                y = obs[site]
                dy = y - y.mean()
                yy = (dy * dy).sum()
                nse = 1 - ((swe - y) ** 2).sum() / yy
                r = (dx * dy).sum() / np.sqrt(ss * yy)
                kge = 1 - np.sqrt(
                    (r - 1) ** 2
                    + (np.sqrt(ss / yy) - 1) ** 2
                    + (mu / y.mean() - 1) ** 2
                )
                row.extend([nse, kge])
            rows.append(row)
            if limit is not None and nxt < limit:
                assert nxt > x
                values.append(nxt)
        proc.stdin.close()
    assert proc.returncode == 0
    return hill, rows


def sweep(probe, archive, obs, rule, mode, workers, points=None):
    lo, hi = BOUNDS[rule]
    tasks = []
    for hill in sorted(SITES):
        spec = (probe, archive / "P25/full" / MODES[mode], hill, mode, rule)
        if points is None:
            # Binary-exact tile starts split the exhaustive threshold walk.
            cuts = np.arange(lo, hi + 0.125, 0.125)
            tasks.extend(
                [(*spec, [float(a)], b, obs) for a, b in itertools.pairwise(cuts)]
            )
            tasks.append((*spec, [float(hi)], None, obs))
        else:
            tasks.extend(
                [
                    (*spec, points[j : j + 64], None, obs)
                    for j in range(0, len(points), 64)
                ]
            )
    rows = {h: [] for h in SITES}
    with ProcessPoolExecutor(workers) as pool:
        for hill, part in pool.map(job, tasks):
            rows[hill].extend(part)
    tables = []
    for h in sorted(SITES):
        columns = [f"{s}_{h}_{metric}" for s in PAIRS[h] for metric in ["nse", "kge"]]
        t = (
            pd.DataFrame(rows[h], columns=["value_c", *columns])
            .set_index("value_c")
            .sort_index()
        )
        assert t.index.is_unique
        tables.append(t)
    out = pd.concat(tables, axis=1).sort_index().ffill()
    assert np.isfinite(out).all().all()
    for metric in ["nse", "kge"]:
        for site in sorted(obs):
            cols = [
                k
                for k in out
                if k.startswith(str(site) + "_") and k.endswith("_" + metric)
            ]
            out[f"s{site}_{metric}"] = out[cols].mean(axis=1)
        out[metric] = out[[f"s{s}_{metric}" for s in sorted(obs)]].mean(axis=1)
    out["joint"] = (out.nse + out.kge) / 2
    out["mode"] = mode
    out["rule"] = rule
    print(mode, rule, len(out), out.joint.idxmax(), out.joint.max(), flush=True)
    return out


def main(a):
    tmp = a.root / "station"
    build(tmp)
    probe = tmp / "probe"
    obs = observations(a.hp / "recheck")
    verify(probe, a.archive, a.hp)
    for rule in ["HP", "RST"]:
        grid = np.arange(-2000, 4001) / 1000 if rule == "HP" else None
        t = sweep(probe, a.archive, obs, rule, "D", a.workers, grid)
        t.to_csv(tmp / f"{rule}.csv")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ["archive", "root", "hp"]:
        p.add_argument(arg, type=Path)
    p.add_argument("--workers", type=int, default=38)
    main(p.parse_args())
