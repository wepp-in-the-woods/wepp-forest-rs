"""Alternate warmed January replays with a single worker and identical output checks."""

import csv
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

archive, out = map(Path, sys.argv[1:])
series = ["route-600", "volume-600", "volume-120", "route-60", "volume-60"]
with (
    tempfile.TemporaryDirectory(dir=out) as tmp,
    (out / "repeat.csv").open("w") as stream,
):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["repeat", "trial", "wall_s", "cpu_s"])
    for i in range(3):
        for trial in series if i % 2 == 0 else reversed(series):
            method, step = trial.split("-")
            cmd = [out / (method + step), archive / "n040/snap", "jan97", tmp]
            begin = resource.getrusage(resource.RUSAGE_CHILDREN)
            start = time.perf_counter()
            subprocess.run(cmd, check=True)
            wall = time.perf_counter() - start
            end = resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu = end.ru_utime - begin.ru_utime + end.ru_stime - begin.ru_stime
            for name in ["days.csv", "flow.csv"]:
                assert (Path(tmp) / name).read_bytes() == (
                    out / "jan97" / f"{method}-040-{step}" / name
                ).read_bytes()
            writer.writerow([i + 1, trial, wall, cpu])
            stream.flush()
