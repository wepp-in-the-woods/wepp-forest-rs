"""Assemble and route five complete event windows, replacing four days only."""

import csv
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from verify import dates, measure

modes = ["generated", "uniform", "station"]
routers = ["route600", "volume60", "route60", "volume600"]
left = {"jan97": 8, "dec05": 9, "jan17": 7, "apr18": 8, "oct21": 8}


def run(w):
    amounts = np.load(w / "hill.npy")
    assert (w / "captured").exists()
    (w / "mc").mkdir(exist_ok=True)
    if not (w / "mc/n040").exists():
        (w / "mc/n040").symlink_to(w / "full")
    for i, (event, days) in enumerate(dates.items()):
        for j, name in enumerate(modes):
            path = w / "inputs" / name
            path.mkdir(parents=True, exist_ok=True)
            q = amounts[:, i, j]
            measure.friction.assemble(
                w,
                path,
                j + 1,
                event,
                days,
                left[event],
                q[:, :, :144],
                q[:, :, 144],
                q[:, :, 145],
            )

    def route(job):
        event, name, router = job
        folder = w / "routed" / event / name / router
        folder.mkdir(parents=True, exist_ok=True)
        # Omit the override on the generated control so every endpoint,
        # inlet and closing stock is checked against the coupled run.
        command = [w / "bin" / router, w / "inputs" / name, event, folder]
        if name != "generated" and router == "route600":
            command.append("0.040")
        start = time.perf_counter()
        subprocess.run(command, check=True)
        return [*job, time.perf_counter() - start]

    jobs = [(e, m, r) for e in dates for m in modes for r in routers]
    with ThreadPoolExecutor(max_workers=6) as pool, (w / "times.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["event", "schedule", "router", "wall_s"])
        for row in pool.map(route, jobs):
            writer.writerow(row)
            f.flush()


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
