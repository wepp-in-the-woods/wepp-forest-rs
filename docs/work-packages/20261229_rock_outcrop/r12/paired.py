"""Hold every input except exposure fixed for the continental comparison."""

import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from hills import HERE, rows, sha, stage

sys.path.insert(0, str(HERE.parent / "r4"))
from regroup import shared

x, gw, archive, exe = (Path(os.environ[k]).resolve() for k in ("X", "G", "D", "E"))
assert __debug__
if exe.name == "retry":
    assert sha(exe) == (x / "retry.sha").read_text().strip()
else:
    assert (
        sha(exe)
        == json.loads((HERE.parent / "r11/inventory.json").read_bytes())["inventory"][
            "forest"
        ]["sha256"]
    )


def setup():
    for label in ("C", "E", "shared", "repeat"):
        (x / label).mkdir()
    stage(x, gw, archive, ["C"])
    for i in range(1, 865):
        main = x / "C" / str(i)
        soil = f"p{i}.soil.yaml"
        doc = json.loads((main / soil).read_bytes())
        old = json.loads((x / "D0" / str(i) / "D0.yaml").read_bytes())
        paired = x / "E" / str(i)
        record = json.loads((x / "CE" / f"p{i}.base.evidence.json").read_bytes())
        changes = False
        for a, b, t in zip(doc["ofes"], old["ofes"], record["footprints"], strict=True):
            assert a["mineral"] is not None
            assert abs(t["bedrock_m2"] / t["area_m2"] - b["rock_area_fraction"]) < 1e-11
            if t["rubble_m2"] > 0:
                a["rock_area_fraction"] = t["bedrock_m2"] / t["area_m2"]
                changes = True
        if changes:
            shutil.copytree(main, paired, symlinks=True)
            (paired / soil).write_text(json.dumps(doc, sort_keys=True))
        else:
            paired.symlink_to(main, target_is_directory=True)
        if i in (149, 790, 793):
            d = x / "shared" / str(i)
            shutil.copytree(main, d, symlinks=True)
            man = f"p{i}.man"
            (d / man).unlink()
            shared(main / man, d / man)
        if i in (149, 793):
            shutil.copytree(main, x / "repeat" / str(i), symlinks=True)


def launch(pair):
    arm, i = pair
    d = x / arm / str(i)
    if d.is_symlink() or not d.is_dir():
        return
    if (d / "ok").exists():
        assert sha(d / "pass.hbp") == (d / "ok").read_text().strip()
        return
    with (d / "log").open("x") as log:
        proc = subprocess.run(
            [
                "/usr/bin/time",
                "-o",
                "time",
                "-f",
                "%e,%U,%S,%M",
                exe,
                "hillslopes",
                d / "output",
                d / "run.toml",
                "--threads",
                "1",
            ],
            cwd=d,
            check=False,
            stdout=log,
            stderr=log,
        )
    if proc.returncode == 0:
        (d / "pass.hbp").symlink_to(f"output/H{i}.hbp")
        (d / "ok").write_text(sha(d / "pass.hbp") + "\n")
    print(f"{time.time()} {arm} {i} {proc.returncode}", flush=True)
    if proc.returncode:
        return 1


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        setup()
    else:
        order = [
            int(r["hill"])
            for r in sorted(rows("hill_cost.csv"), key=lambda r: -float(r["cpu_s"]))
            if r["arm"] == "D0"
        ]
        assert exe.name == "retry"
        arms = sys.argv[2:]
        assert (
            arms
            and len(set(arms)) == len(arms)
            and set(arms) <= {"C", "E", "F", "Z", "repeat", "shared"}
        )
        with ThreadPoolExecutor(max_workers=int(sys.argv[1])) as pool:
            failures = list(pool.map(launch, [(a, i) for i in order for a in arms]))
        if any(failures):
            raise SystemExit(f"{sum(filter(None, failures))} failed histories")
