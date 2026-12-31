"""R2 isolated Cedar experiments. Each scratch process owns a single HBP and side ledgers."""

import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "r1"))
from replay import profile, put, sha

R1 = HERE.parent / "r1/results"


def read(n):
    return pd.read_csv(R1 / f"{n}.csv")


def stage(work, source, project):
    o = read("ofes")
    contact = set(zip(*[read("contacts")[k] for k in ("hill", "ofe")]))
    ref = read("decks").set_index("hill")
    base = work / "spatial"
    other = work / "mixed"
    shutil.copytree(source, base)
    shutil.copytree(source, other)
    manifest = {
        row[66:]: row[:64] for row in (R1 / "history.sha256").read_text().splitlines()
    }
    proxy = project / "soils/61825.sol"
    tables = []
    for p in sorted(base.iterdir()):
        if p.suffix != ".sol":
            assert sha(p) == manifest["gw8/full/Map/hills/" + p.name]
    for i, g in o.groupby("hill"):
        p = base / f"p{i}.sol"
        assert sha(p) == ref.loc[i, "spatial_sha256"]
        rows = p.read_text().splitlines()
        j = rows.index("Any comments:") + 2
        new = rows[:j]
        for r in g.itertuples():
            n = int(rows[j].rsplit("'", 1)[1].split()[0])
            assert (r.contact_cm == 0) == (r.mode == 61829)
            if r.mode == 61829:
                new.extend(profile(proxy, rows[j]))
                new[4 + r.ofe] = (
                    f"# R2 OFE {r.ofe} | 61829 remainder proxy 61825 | {r.specialization}"
                )
            else:
                new.extend(rows[j : j + n + 1])
            new.append(rows[j + n + 1])
            j += n + 2
        assert j == len(rows)
        (other / p.name).write_text("\n".join(new) + "\n")
        for arm in ["B", "C", "M", "D0", "D1"]:
            path = work / arm / str(i)
            path.mkdir(parents=True)
            vals = []
            for r in g.itertuples():
                f = {
                    "B": 1.0,
                    "M": 1.0,
                    "C": float(r.mode != 61829),
                    "D0": 1 - r.mapped_rock,
                    "D1": 1 - r.mapped_rock,
                }[arm]
                blocked = arm == "D1" and (i, r.ofe) in contact
                vals.append(f"{f} {int(blocked)}\n")
            (path / "fractions").write_text("".join(vals))
            soil = (other if arm in ("M", "D0", "D1") else base) / p.name
            tables.append(
                {
                    "hill": i,
                    "arm": arm,
                    "ofes": len(g),
                    "length": g.length_m.sum(),
                    "area": g.area_m2.sum(),
                    "role": g.role.iloc[0],
                    "fraction_sha": sha(path / "fractions"),
                    "soil_sha": sha(soil),
                    "proxy_sha": sha(proxy)
                    if arm in ("M", "D0", "D1") and (g["mode"] == 61829).any()
                    else "",
                }
            )
    (work / "results").mkdir()
    put(pd.DataFrame(tables), work / "results/cases.csv")


def job(work, arm, i):
    path = work / arm / str(i)
    exe = work / "solver"
    ref = work / ("mixed" if arm in ("M", "D0", "D1") else "spatial")
    with (path / "pass.hbp").open("xb") as stream, (path / "log").open("x") as log:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost,%e,%U,%S,%M",
                exe,
                "write-pass",
                ref / f"p{i}.run.toml",
            ],
            cwd=path,
            check=False,
            stdout=stream,
            stderr=log,
        ).returncode
    if rc == 0:
        (path / "ok").write_text(sha(exe))
    print(arm, i, rc, flush=True)
    return rc


def run(work, workers, ids):
    t = pd.read_csv(work / "results/cases.csv")
    items = []
    for i, g in t.groupby("hill"):
        if ids and i not in ids:
            continue
        for (soil, frac), pairs in g.groupby(["soil_sha", "fraction_sha"], sort=False):
            a = pairs.arm.iloc[0]
            for b in pairs.arm[1:]:
                (work / b / str(i) / "reuse").write_text(a)
            if not (work / a / str(i) / "ok").exists():
                items.append((pairs.length.iloc[0], a, i))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(job, work, a, i) for _, a, i in sorted(items, reverse=True)]
        assert not sum(f.result() for f in jobs)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "stage":
        stage(work, *map(Path, sys.argv[3:5]))
    else:
        run(work, int(sys.argv[2]), list(map(int, sys.argv[3:])))
