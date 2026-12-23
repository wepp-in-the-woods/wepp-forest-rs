"""Match products for all P11 repetitions and summarize separate work counters."""

import csv
import shutil
import sys
from pathlib import Path
from statistics import median

from measure import compare


def analyze(w, dest):
    with (w / "work.csv").open() as f:
        counts = csv.reader(f)
        header = next(counts)
        counts = [list(map(int, row)) for row in counts]
    with (dest / "work.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["deck", "ofe", "phase", *header[5:]])
        for deck in [1617, 1660]:
            for ofe in [1, 2, 3, 0]:
                for phase in [0, 1, 2, 3]:
                    rows = [
                        r
                        for r in counts
                        if r[0] == deck
                        and (not ofe or r[1] == ofe)
                        and (phase == 3 or r[4] == phase)
                    ]
                    if not rows:
                        continue
                    vals = [
                        (max if "max_" in header[i] else sum)(r[i] for r in rows)
                        for i in range(5, len(header))
                    ]
                    writer.writerow([deck, ofe, phase, *vals])
    series = w / "paired"
    shutil.copy(series / "raw.csv", dest / "times.csv")
    with (series / "raw.csv").open() as f:
        data = list(csv.DictReader(f))
    assert len(data) == 40 and all(
        r["exit"] == "0" and r["complete"] == "True" for r in data
    )
    by = {(r["id"], r["mode"], int(r["rep"])): r for r in data}
    with (dest / "scores.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "deck",
                "mode",
                "min_s",
                "median_s",
                "max_s",
                "cpu_s",
                "max_KiB",
                "native_ratio",
                "vs_reuse",
            ]
        )
        for deck in ["1617", "1660"]:

            def metric(mode, col="wall_s", deck=deck):
                return [float(by[deck, mode, k][col]) for k in [1, 2, 3]]

            for mode in ["native", "fixed", "reuse", "ranges", "constants"]:
                if mode != "native":
                    for rep in range(4):
                        compare(
                            w / "hist" / deck / "fixed", series / deck / str(rep) / mode
                        )
                y = metric(mode)
                ratios = [
                    median(a / b for a, b in zip(y, metric(baseline), strict=True))
                    for baseline in ["native", "reuse"]
                ]
                writer.writerow(
                    [
                        deck,
                        mode,
                        min(y),
                        median(y),
                        max(y),
                        median(metric(mode, "cpu_s")),
                        int(max(metric(mode, "rss_kib"))),
                        *ratios,
                    ]
                )


if __name__ == "__main__":
    analyze(*map(Path, sys.argv[1:]))
