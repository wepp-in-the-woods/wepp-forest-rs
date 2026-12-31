"""Replay matched, frost-enabled soil decks from the conductivity screen."""

import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "conductivity"))
from extract import collect
from run import IDS, N5


def original(archive, basin, mode):
    return (
        archive
        / ("cedar" if basin == "cedar" else "conductivity/blackwood")
        / (mode + ("-both" if basin == "cedar" else "-active"))
    )


def launch(job):
    home, i, _cost = job
    with (home / f"{i}.log").open("x") as out, (home / f"{i}.err").open("x") as err:
        proc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                home / f"hills/{i}",
                home / f"runs/p{i}.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=out,
            stderr=err,
            check=False,
        )
    if proc.returncode:
        print(home, i, (home / f"{i}.err").read_text()[-500:], flush=True)
    return proc.returncode


if __name__ == "__main__":
    archive, work = (Path(x).resolve() for x in sys.argv[1:3])
    binary = work / "listed/target/release/wepp-forest-rs"
    assert binary.is_file()
    jobs = []
    hashes = pd.read_csv(N5 / "inputs.csv")
    cases = []
    for b, ids in IDS.items():
        for m in ["D", "S"]:
            src = archive / b / (m + "-both")
            before = original(archive, b, m)
            h = hashlib.sha256()
            for f in sorted((src / "runs").iterdir()):
                h.update(
                    f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest()
                )
            assert (
                h.hexdigest()
                == hashes.query("basin==@b and mode==@m and case=='both'").sha256.item()
            )
            cost = pd.read_csv(src / "audit.csv").set_index("hill").cpu_s
            home = work / b / (m + "-listed")
            home.mkdir(parents=True)
            (home / "runs").symlink_to(before / "runs", target_is_directory=True)
            for i in ids:
                sol = (
                    (before / f"runs/p{i}.sol")
                    .read_text()
                    .split("Any comments:")[1]
                    .strip()
                    .splitlines()
                )
                n, flag = map(int, sol.pop(0).split())
                assert flag == 1
                for _ in range(n):
                    rows = int(sol.pop(0).split("'")[4].split()[0])
                    depth = float(sol[rows - 1].split()[0])
                    assert depth >= 400 and depth % 200 == 0
                    del sol[: rows + 1]
                jobs.append((home, i, cost.loc[i]))
            cases.append((archive, work, b, m, "listed"))
            for ref in ["active", "archive"]:
                target = work / "daily" / b / (m + "-" + ref)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(
                    archive / "conductivity/daily" / b / target.name,
                    target_is_directory=True,
                )
    jobs.sort(key=lambda j: -j[2])
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        failures = list(pool.map(launch, jobs))
        print(len(jobs), sum(bool(f) for f in failures), flush=True)
        assert not any(failures)
        list(pool.map(collect, cases))
