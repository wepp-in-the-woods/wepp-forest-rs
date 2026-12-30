"""Fresh full-history projects, with explicit reuse of unchanged R4 controls."""

import csv
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
R4 = HERE.parent / "r4/results"
spec = importlib.util.spec_from_file_location("legacy", HERE.parent / "r8/replay.py")
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(name):
    with (R4 / name).open() as stream:
        return list(csv.DictReader(stream))


def stage(x, gw, archive, arms):
    digests = {l[66:]: l[:64] for l in (R4 / "inputs.sha256").read_text().splitlines()}
    origin = gw / "Map/hills"
    common = x / "common"
    common.mkdir(exist_ok=True)
    for entry, expected in digests.items():
        if entry.startswith("gw8/full/Map/hills/"):
            path = origin / Path(entry).name
            assert sha(path) == expected, path
            target = common / path.name
            if not target.exists():
                target.write_bytes(path.read_bytes())
            assert sha(target) == expected
    cases = {(r["arm"], int(r["hill"])): r for r in rows("cases.csv")}
    for i in range(1, 865):
        p = f"p{i}"
        control = common / f"{p}.run.toml"
        assert control.is_file()
        for arm in arms:
            dest = x / arm / str(i)
            if arm in ("A", "B", "M", "D0"):
                row = cases[arm, i]
                folder = archive / "inputs" / ("M" if arm == "D0" else arm)
                sol = folder / f"{p}.sol"
                assert sha(sol) == row["soil_sha"]
                if arm == "A":
                    assert sha(sol) == sha(common / sol.name)
                if arm == "D0":
                    assert (
                        sha(archive / arm / str(i) / "fractions") == row["fraction_sha"]
                    )
                    legacy.stage(archive, x / "converted", i)
                    sol = x / "converted" / str(i) / "D0.yaml"
                elif arm in ("B", "M") and row["source"] != arm and i not in cohort:
                    dest.symlink_to(
                        x / row["source"] / str(i), target_is_directory=True
                    )
                    continue
            else:
                sol = x / "soils" / f"{p}.soil.yaml"
            dest.mkdir()
            for name in [
                "frost.txt",
                "pmetpara.txt",
                f"{p}.man",
                f"{p}.slp",
                f"{p}.cli",
            ]:
                assert (common / name).exists(), name
                (dest / name).symlink_to(common / name)
            (dest / sol.name).write_bytes(sol.read_bytes())
            (dest / "run.toml").write_text(
                control.read_text().replace(f"{p}.sol", sol.name)
            )


def run(job):
    arm, i = job
    d = x / arm / str(i)
    if d.is_symlink():
        return 0
    if (d / "ok").exists():
        assert sha(d / "pass.hbp") == (d / "ok").read_text().strip()
        return 0
    with (d / "temp").open("wb") as out, (d / "log").open("w") as log:
        proc = subprocess.run(
            [
                "/usr/bin/time",
                "-o",
                "time",
                "-f",
                "%e,%U,%S,%M",
                exe,
                "write-pass",
                "run.toml",
            ],
            cwd=d,
            check=False,
            stdout=out,
            stderr=log,
        )
    if proc.returncode == 0:
        (d / "temp").replace(d / "pass.hbp")
        (d / "ok").write_text(sha(d / "pass.hbp") + "\n")
    print(f"{time.time()} {arm} {i} {proc.returncode}", flush=True)
    return proc.returncode


if __name__ == "__main__":
    assert __debug__
    x, gw, archive, exe = (Path(os.environ[k]).resolve() for k in ("X", "G", "D", "E"))
    assert (
        sha(exe)
        == json.loads((HERE.parent / "r11/inventory.json").read_bytes())["inventory"][
            "forest"
        ]["sha256"]
    )
    cohort = {int(r["hill"]) for r in rows("../../r1/results/decks.csv")}
    assert len(cohort) == 102
    arms = sys.argv[3:]
    order = [
        int(r["hill"])
        for r in sorted(rows("hill_cost.csv"), key=lambda r: -float(r["cpu_s"]))
        if r["arm"] == "D0"
    ]
    assert sorted(order) == list(range(1, 865))
    if sys.argv[1] == "stage":
        for a in arms:
            (x / a).mkdir()
        stage(x, gw, archive, arms)
    with ThreadPoolExecutor(max_workers=int(sys.argv[2])) as pool:
        failed = sum(pool.map(run, [(a, i) for i in order for a in arms]))
    if failed:
        raise SystemExit(f"{failed} failed jobs")
