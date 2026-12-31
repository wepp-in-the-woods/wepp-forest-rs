"""Run paired synthetic profile changes in an empty scratch directory."""

import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "d5_sync"))
from sync_histories import launch
from sync_reduce import digest, sha

ALT = {"blackwood": 581, "cedar": 101}
BINARY = "model/target/release/wepp-forest-rs"


def cases():
    for basin in ALT:
        for kind in ("depth", "soil"):
            for side in ("down", "up"):
                for k in (8, 16) if (kind, side) == ("depth", "down") else (8,):
                    for n in (160, 80):
                        yield basin, kind + "-" + side, k, n


def key(basin, label, k, n):
    return f"{label}/0.5-{k}/{basin}/D-room-{n}"


def profile(path):
    text = path.read_text()
    assert text.startswith("7778\n")
    head, body = text.split("Any comments:\n")
    rows = body.splitlines()
    layers = int(rows[1].rsplit("'", 1)[1].split()[0])
    return head + "Any comments:\n" + rows[0] + "\n", rows[1 : layers + 3]


def stage(work, archive, decks):
    manifest = pd.read_csv(BASE / "d5_sync/manifest.csv").set_index("path")
    inv = pd.read_csv(BASE / "d3/inventory.csv")
    for name in (BINARY, "build.log"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(archive / name, work / name)
    assert (
        sha(work / BINARY) == (BASE / "d5_sync/binaries.sha256").read_text().split()[0]
    )
    for basin, label, k, n in cases():
        path = key(basin, "integrated", k, n)
        source = archive / path
        assert digest(source) == manifest.loc[path, "deck"]
        dst = work / "input" / key(basin, label, k, n)
        shutil.copytree(source / "runs", dst / "runs")
        for file in ("trial", "study-arm", "inflow"):
            shutil.copyfile(source / file, dst / file)
        soil = dst / "runs/p1.sol"
        header, original = profile(soil)
        assert header + "\n".join(original * n) + "\n" == soil.read_text()
        if label.startswith("soil"):
            h = ALT[basin]
            other = decks / basin / f"D-room/runs/p{h}.sol"
            assert {sha(other)} == set(
                inv.loc[(inv.basin == basin) & (inv.hill == h), "sha256"]
            )
            _, changed = profile(other)
            changed[-1] = original[-1]  # 7778 requires one restrictive row across OFEs.
        else:
            changed = original[:-2] + original[-1:]
            changed[0], hits = re.subn(
                r"(.*'\s+)\d+", rf"\g<1>{len(changed) - 2}", changed[0]
            )
            assert hits == 1
        halves = [changed * (n // 2), original * (n // 2)]
        if label.endswith("down"):
            halves.reverse()
        soil.write_text(header + "\n".join(halves[0] + halves[1]) + "\n")


def run(work, case):
    folder = key(*case)
    dst = work / folder
    dst.mkdir(parents=True)
    launch(work, dst, f"0.5 {case[2]} integrated", work / "input" / folder)


if __name__ == "__main__":
    scratch, archive, decks = map(Path, sys.argv[1:])
    assert scratch.is_absolute() and not any(scratch.iterdir())
    stage(scratch, archive, decks)
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(lambda case: run(scratch, case), cases()))
