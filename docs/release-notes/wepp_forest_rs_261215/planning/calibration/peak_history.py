"""Replay three documented storms from 2000 through 2099 with both Linux builds."""

import csv
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from grid import HERE, digest, replay

STORMS = {42: "2065-04-12", 93: "2088-02-10", 44: "2079-07-16"}
HASH = "cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda"


def simulate(case):
    i, version = case
    base = root / f"{i}-{version}"
    runs = base / "runs"
    runs.mkdir(parents=True)
    (base / "output").mkdir()
    for p in [*src.glob("*.txt"), *src.glob(f"p{i}.*")]:
        (runs / p.name).symlink_to(p.resolve(strict=True))
    control = runs / f"p{i}.run"
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    native = version == "beta"
    if not native:
        deck = runs / f"p{i}.run.toml"
        deck.write_text(replay.render(control))
    with (base / "log").open("wb") as log, (base / "daily.csv").open("wb") as daily:
        subprocess.run(
            [binary / "beta_hill"] if native else [binary / "rust", "run", deck],
            input=control.read_bytes() if native else None,
            stdout=log if native else daily,
            stderr=log,
            cwd=runs,
            env=env,
            check=True,
        )
    when = date.fromisoformat(STORMS[i])
    if native:
        assert (
            "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (base / "log").read_text()
        )
        path = base / "output" / f"H{i}.element.dat"
        with path.open() as f:
            labels = next(f).split()
            assert [labels[j] for j in (5, 7, 23)] == ["Runoff", "PeakRO", "SedLeave"]
            rows = [r for line in f if (r := line.split()) and r[0] == "1"]
            assert max(int(r[3]) for r in rows) == 100
            (target,) = [
                r
                for r in rows
                if list(map(int, r[1:4])) == [when.day, when.month, when.year - 1999]
            ]
            values = [float(target[j]) for j in (5, 7, 23)]
    else:
        path = base / "daily.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
            assert len(rows) == 36525
            (target,) = [
                r
                for r in rows
                if int(r["simulation_year"]) == when.year - 1999
                and int(r["julian_day"]) == when.timetuple().tm_yday
            ]
            values = [
                float(target[k]) for k in ("runoff_mm", "peak_mm_h", "sed_leave_kg_m")
            ]
    return [i, when, version, *values, digest(path)]


if __name__ == "__main__":
    src, binary, root = (Path(s).resolve() for s in sys.argv[1:])
    assert (
        digest(binary / "beta_hill") == HASH
        and digest(binary / "rust") == replay.hashes["old"]
    )
    with ThreadPoolExecutor(6) as pool:
        results = list(
            pool.map(simulate, [(i, v) for i in STORMS for v in ("beta", "rust")])
        )
    with (HERE / "storms.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "id",
                "date",
                "model",
                "runoff_mm",
                "peak_mm_h",
                "sediment_kg_m",
                "output_sha256",
            ]
        )
        writer.writerows(results)
