"""Two independent strip replays, followed by the whole-plane cases."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "20261222_coupled_pulses"
RULES = ["Passive", "Retain", "Ponded", "Rewet", "Refill"]
GRIDS = [32, 64, 128, 256, 512]
LOCAL = (1641, "pond", "short", 256, 0.375, "on", "local")


def matrix():
    yield from primary()
    # Follow the largest rewetting spike on 925 at neighboring resolutions.
    for n, c in [(64, 0.375), (256, 0.375), (128, 0.1875), (128, 0.09375)]:
        for erosion in ["on", "off"]:
            yield 925, "deep", "short", n, c, erosion, "plane"


def primary():
    for n in reversed(GRIDS):
        clocks = {
            512: [0.375],
            256: [0.09375, 0.1875, 0.375],
            128: [0.09375, 0.1875, 0.375],
            64: [0.046875, 0.375],
            32: [0.0234375, 0.046875, 0.09375, 0.1875, 0.375],
        }
        for c in clocks[n]:
            for erosion in ["on", "off"]:
                yield 1641, "pond", "short", n, c, erosion, "plane"
    for site in [1641, 925]:
        for loss in ["sealed", "storage", "intake", "both", "deep", "pond"]:
            for seq in (
                ["short", "late", "patch"] if loss in ["pond", "both"] else ["short"]
            ):
                if (site, loss, seq) == (1641, "pond", "short"):
                    continue
                for erosion in ["on", "off"]:
                    yield site, loss, seq, 128, 0.375, erosion, "plane"


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def local_check(folder):
    test = [r for r in read(folder / "local.csv") if r["rule"] == "Passive"]
    old = read(OLD / "trace.csv")
    for a, b in zip(test, old, strict=True):
        for k in [
            "phase",
            "strip",
            "end_s",
            "opening_kg",
            "in_kg",
            "out_kg",
            "out_m3",
            "stock_ratio",
            "exit_ratio",
            "closing_m3",
            "closing_kg",
        ]:
            assert a[k.replace("closing", "mobile")] == b[k], (k, a, b)
    print(len(test), "original transfers and closing stocks matched", flush=True)


def run(root):
    lab = root / "lab"

    def one(config):
        folder = root / "-".join(map(str, config))
        folder.mkdir()
        shutil.copy(lab / "inputs.csv", folder)
        args = [*config[:5], 1, *config[5:]]
        with (folder / "log").open("w") as log:
            result = subprocess.run(
                [lab / "target/release/waves", *map(str, args)],
                cwd=folder,
                stdout=log,
                stderr=log,
                check=False,
            )
        if result.returncode:
            print(config, (folder / "log").read_text()[:500], flush=True)
            raise RuntimeError(config)
        return folder

    sample = one(LOCAL)
    local_check(sample)
    configs = list(matrix())
    print(len(configs), "whole planes", flush=True)
    with ThreadPoolExecutor(12) as pool:
        paths = dict(zip(configs, pool.map(one, configs), strict=True))
    return {LOCAL: sample, **paths}


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
