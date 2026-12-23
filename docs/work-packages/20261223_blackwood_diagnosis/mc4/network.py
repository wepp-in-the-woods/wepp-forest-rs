"""Manual fixed-forcing replay. Use new output directories and read-only S8 snapshots."""

import csv
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
old = here.parents[1] / "20261222_s8_blackwood/calibration/mc4"
rev = "4587bff76786f90c2289cb1a80aa50fc3dafd5de"
steps = [600, 120, 60, 30, 15]
events = ["jan97", "dec05", "jan17", "apr18", "oct21"]
histories = ["040", "100", "same"]


def build(out):
    out.mkdir()
    (out / "src").mkdir()
    channel = subprocess.check_output(["git", "show", rev + ":src/channel.rs"])
    (out / "src/channel.rs").write_bytes(channel)
    subprocess.run(
        [sys.executable, "-B", old / "build.py", out, *map(str, steps)],
        cwd=out,
        check=True,
    )
    (out / "volume.rs").write_bytes((here / "volume.rs").read_bytes())
    for step in steps:
        src = (out / f"route{step}.rs").read_text()
        prefix = src[: src.index("fn main()")]
        path = out / f"volume{step}.rs"
        path.write_text(prefix + (here / "network.rs").read_text())
        subprocess.run(
            [
                "rustc",
                "--edition=2024",
                "-O",
                "-A",
                "warnings",
                path,
                "-o",
                path.with_suffix(""),
            ],
            check=True,
        )


def replay(job):
    method, step, event, history = job
    folder = out / event / f"{method}-{history}-{step}"
    folder.mkdir(parents=True, exist_ok=True)
    snapshot = archive / ("n100" if history == "100" else "n040") / "snap"
    args = [out / f"{method}{step}", snapshot, event, folder]
    if history == "same":
        args.append("0.100")
    start = time.perf_counter()
    subprocess.run(args, check=True)
    duration = time.perf_counter() - start
    if step == 600 and method == "route":
        for name in ["days.csv", "flow.csv"]:
            assert (folder / name).read_bytes() == (
                archive / "results" / event / f"{history}-600" / name
            ).read_bytes()
    return [*job, duration]


if __name__ == "__main__":
    archive, out = [Path(v).resolve() for v in sys.argv[1:3]]
    build(out)
    jobs = [
        (m, step, event, h)
        for step in steps
        for event in events
        for h in histories
        for m in ["route", "volume"]
    ]
    with (
        ThreadPoolExecutor(max_workers=8) as workers,
        (out / "times.csv").open("w") as stream,
    ):
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["method", "step", "event", "history", "seconds"])
        for result in workers.map(replay, jobs):
            writer.writerow(result)
            stream.flush()
