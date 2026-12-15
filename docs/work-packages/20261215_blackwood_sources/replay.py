"""Replay Blackwood with private inputs. Keep original hill IDs and climate."""

import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE.parents[2] / "target/release/wepp-forest-rs"
BARE = (334, 535, 547, 550, 556)
FOREST = (534, 548, 557, 565, 567, 571, 574)
SITES = BARE + FOREST
ALL = range(1, 587)
PHASE = {"cool": -1, "warm": 1}
# Names describe the rain-snow threshold, not an air temperature change.
CASES = {
    "control": ALL,
    "no_adjust": BARE,
    "K60": BARE,
    "K60_fixed": BARE,
    "forest_man": BARE,
    "forest_Kr": BARE,
    "floor": BARE,
    "floor_off": BARE,
    "forest_deck": BARE,
    "bare_deck": FOREST,
    **{k: ALL for k in PHASE},
}
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}


def modify(lines, i, col, old, new):
    m = list(re.finditer(r"\S+", lines[i]))[col]
    assert float(m[0]) == old
    lines[i] = lines[i][: m.start()] + str(new) + lines[i][m.end() :]


def stage(src, work, case, sites):
    d = work / case
    runs = d / "runs"
    runs.mkdir(parents=True)
    (d / "output").mkdir()
    for f in (src / "runs").iterdir():
        if re.match(r"p\d", f.name):
            continue
        if f.name == "pw0.slp":
            f = work / "corrected/runs/pw0.slp"
        if f.name == "snow.txt" and case in PHASE:
            lines = f.read_text().splitlines(keepends=True)
            modify(lines, 0, 0, 0, PHASE[case])
            (runs / f.name).write_text("".join(lines))
        else:
            (runs / f.name).symlink_to(f)
    for h in ALL:
        if h not in sites:
            (d / f"output/H{h}.hbp").symlink_to(src / f"output/H{h}.hbp")
            continue
        for ext in ["cli", "run", "slp", "man", "sol"]:
            donor = h
            if ext in ["sol", "man"]:
                if case == "forest_deck" or (case == "forest_man" and ext == "man"):
                    donor = 534
                if case == "bare_deck":
                    donor = 334
            f = src / f"runs/p{donor}.{ext}"
            dest = runs / f"p{h}.{ext}"
            if ext != "sol" or case in [
                "control",
                "forest_deck",
                "bare_deck",
                "forest_man",
                *PHASE,
            ]:
                dest.symlink_to(f)
                continue
            lines = f.read_text().splitlines(keepends=True)
            assert lines[0].strip() == "9002" and "'bare'" in lines[-5]
            if case in ["no_adjust", "K60_fixed"]:
                modify(lines, -5, 0, 1, 0)
            if case in ["K60", "K60_fixed"]:
                modify(lines, -3, 2, 10, 60)
            if case == "forest_Kr":
                # Quoted name contains spaces. Count back from critical shear.
                modify(lines, -4, -2, 0.0001, 8e-5)
            if case in ["floor", "floor_off"]:
                lines[0] = "9003\n"
                lines[-5] = (
                    "1 'bare' 0 'sand loam' " + ("0.1" if case == "floor" else "-9999") + "\n"
                )
            dest.write_text("".join(lines))


def rust(job):
    case, h = job
    d = work / case
    deck = d / f"runs/p{h}.run"
    dest = d / f"output/H{h}.hbp"
    with dest.open("wb") as out:
        subprocess.run([BIN, "write-pass", deck, str(h)], stdout=out, env=env, check=True)
    if case == "control":
        assert dest.read_bytes() == (src / dest.relative_to(d)).read_bytes()
    if case in [*PHASE, "control"] or h in BARE:
        with (d / f"{h}.csv").open("wb") as out:
            subprocess.run([BIN, "run", deck], stdout=out, env=env, check=True)
    if case not in PHASE and h in SITES:
        subprocess.run([BIN, "run", deck, "--parquet", d / str(h), str(h)], env=env, check=True)
        if h in [334, 535, 534]:
            with (d / f"{h}.trace").open("wb") as out:
                subprocess.run(
                    [BIN, "run", deck, "--trace", "12", "298"],
                    stdout=subprocess.DEVNULL,
                    stderr=out,
                    env=env,
                    check=True,
                )


def native(job):
    case, h = job
    d = work / "native" / case / str(h)
    runs = d / "runs"
    runs.mkdir(parents=True)
    (d / "output").mkdir()
    for f in (work / case / "runs").iterdir():
        if f.name.startswith(f"p{h}.") or f.suffix == ".txt" or f.name == "chan.inp":
            shutil.copyfile(f, runs / f.name)
    with (runs / f"p{h}.run").open("rb") as deck, (d / "log").open("wb") as out:
        subprocess.run(
            [forest],
            cwd=runs,
            env=env,
            stdin=deck,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert b"COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (d / "log").read_bytes()


def route(case):
    d = work / case
    subprocess.run(
        [BIN, "watershed", d / "runs/pw0.run", d / "routed", "--threads", "3"], check=True, env=env
    )
    print("routed", case, flush=True)


if __name__ == "__main__":
    src, work, forest = [Path(x).resolve() for x in sys.argv[1:4]]
    which = sys.argv[4:] or list(CASES)
    for case in which:
        stage(src, work, case, CASES[case])
    jobs = [(case, h) for case in which for h in CASES[case]]
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(rust, jobs))
    print("Rust complete", len(jobs), flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(native, [(key, h) for key, h in jobs if key not in PHASE and h in SITES]))
    print("Forest complete", flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(route, which))
