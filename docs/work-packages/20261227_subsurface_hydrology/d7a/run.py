"""Manual production histories. Longest hills first, then the complete channel network."""

import csv
import os
import sys
import subprocess
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from cases import ARCHIVE, CASES, case_path


def command(case, name, args):
    with (
        (case / f"{name}.err").open("xb") as err,
        (case / f"{name}.log").open("xb") as log,
    ):
        rc = subprocess.run(
            ["/usr/bin/time", "-f", "cost %e %U %S %M", *args],
            cwd=case,
            stdout=log,
            stderr=err,
        ).returncode
    if rc:
        print(
            "failure", case, name, (case / f"{name}.err").read_text()[-500:], flush=True
        )
    return rc


def hill(i):
    target = case / f"output/H{i}.hbp"
    if target.exists():
        assert target.samefile(case / f"hills/{i}/H{i}.hbp")
        return 0
    out = case / f"hills/{i}"
    rc = command(
        case,
        str(i),
        [model, "hillslopes", out, case / f"runs/p{i}.run.toml", "--threads", "1"],
    )
    if not rc:
        os.link(out / target.name, target)
    print(label, time.strftime("%H:%M:%S"), i, rc, flush=True)
    return rc


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    label = sys.argv[2]
    case = case_path(work, label)
    prior = label != "Q25" and CASES[label][0] == "old"
    model = work / ("prev" if prior else "hills")
    with (ARCHIVE / "audit.csv").open() as f:
        ids = [
            int(r["hill"])
            for r in sorted(csv.DictReader(f), key=lambda r: -float(r["cpu_s"]))
        ]
    assert sorted(ids) == list(range(1, 602))
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        codes = list(pool.map(hill, ids))
    assert not any(codes), sum(codes)
    assert (case / "runs/../output").samefile(case / "output")
    print("routing", time.strftime("%H:%M:%S"), flush=True)
    route = work / ("prior_route" if prior else "route")
    sys.exit(
        command(
            case,
            "route",
            [
                route,
                "watershed",
                "runs/width.toml",
                "out",
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ],
        )
    )
