"""Use the same one-OFE decks and rotating repeat scheme as the load study."""

import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from build_surface import HERE, LAWS

# isort: split
from replay_compaction import KEYS, SITES, compare, run, verify


def timed(job):
    work, _, controls, site, key, arm, _, _ = job
    rows = run(job)
    path = Path(str(site)) / key / arm / "out"
    compare(work / "creep" / path, controls / path)
    return rows


def audit(job):
    work, law, site, key = job
    d = work / law / str(site) / key / "zero-audit"
    d.mkdir()
    fast = d.with_name("zero")
    for file in fast.iterdir():
        if file.is_file() and file.suffix != ".log":
            shutil.copyfile(file, d / file.name)
    with (d / "run0.log").open("w") as log:
        subprocess.run(
            [
                work / law / "zero-audit",
                "hillslopes",
                "out",
                key + ".toml",
                "--threads",
                "1",
            ],
            cwd=d,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    compare(d / "out", fast / "out")
    shutil.rmtree(d / "out")
    print(law, site, key, "checkpoint verified", flush=True)


if __name__ == "__main__":
    work, stations, archive = [Path(x).resolve() for x in sys.argv[1:4]]
    verify(stations)
    jobs = [
        (s, m + "-" + k)
        for k in ["hp-daily", *[v for v in KEYS if v != "hp-daily"]]
        for s in SITES.index
        for m in "DS"
    ]
    with ProcessPoolExecutor(20) as pool:
        if sys.argv[4:] == ["audit"]:
            list(
                pool.map(
                    audit, [(work, law, s, key) for s, key in jobs for law in LAWS[1:]]
                )
            )
        else:
            assert not sys.argv[4:]
            results = pool.map(
                timed,
                [
                    (work, stations, archive / "creep", *params, "zero", i, LAWS)
                    for i, params in enumerate(jobs)
                ],
            )
            pd.DataFrame(r for group in results for r in group).to_csv(
                HERE / "timing.csv", index=False, float_format="%.6f"
            )
