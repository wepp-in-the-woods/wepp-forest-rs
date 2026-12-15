"""Rebuild all Blackwood passes with scaled daily precipitation, including snow."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from convert_run import stage_control

base, work = (Path(x).resolve() for x in sys.argv[1:3])
factors = list(map(int, sys.argv[3:]))
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
exe = work / "model"


def stage(factor):
    folder = work / f"p{factor}"
    runs = folder / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    (folder / "output").mkdir(exist_ok=True)
    for src in (base / "runs").iterdir():
        if src.suffix != ".cli" and not (runs / src.name).exists():
            (runs / src.name).symlink_to(src)
    return folder


folders = {f: stage(f) for f in factors}


def build(i):
    name = f"p{i}.cli"
    lines = (base / "runs" / name).read_text().splitlines(True)
    assert lines[13].split()[3] == "prcp"
    # Only change daily forcing. CLIGEN ip is a dimensionless intensity ratio.
    rain = []
    for idx in range(15, 15 + 4749):
        parts = lines[idx].split()
        assert len(parts) == 13
        if float(parts[3]):
            rain.append((idx, float(parts[3]), parts))
    assert lines[idx].split()[:3] == ["31", "12", "1992"]
    for f, folder in folders.items():
        target = folder / "output" / f"H{i}.hbp"
        if target.exists() and i != "w0":
            continue
        for idx, p, parts in rain:
            parts[3] = f"{p * f / 100:.6f}"
            lines[idx] = " ".join(parts) + "\n"
        (folder / "runs" / name).write_text("".join(lines))
        if i != "w0":
            with target.with_suffix(".tmp").open("wb") as file:
                subprocess.run(
                    [exe, "write-pass", stage_control(folder / "runs" / f"p{i}.run"), str(i)],
                    cwd=folder / "runs",
                    env=env,
                    stdout=file,
                    check=True,
                )
            target.with_suffix(".tmp").rename(target)
    if i != "w0" and i % 50 == 0:
        print(i, flush=True)


build("w0")
with ThreadPoolExecutor(30) as pool:
    list(pool.map(build, range(1, 587)))


def route(folder):
    if not (folder / "routed/water_events.csv").exists():
        subprocess.run(
            [
                exe,
                "watershed",
                stage_control(folder / "runs/pw0.run"),
                folder / "routed",
                "--sediment",
                "daily",
                "--threads",
                "4",
            ],
            env=env,
            check=True,
        )
    print(folder, "done", flush=True)


with ThreadPoolExecutor(6) as pool:
    list(pool.map(route, folders.values()))
