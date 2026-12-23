"""Reduce scratch counters after checking clean/instrumented product equality."""

import csv
import sys
from pathlib import Path

from plan import DEVELOPMENT


def compare(left, right):
    def products(d):
        return {
            p.relative_to(d): p.read_bytes()
            for p in [d / "budget.csv", *d.glob("reports/**/*")]
            if p.is_file()
        }

    expected = products(left)
    assert expected and expected == products(right), (left, right)


def report(work, profiles, timings, mode, clean):
    for idx in DEVELOPMENT:
        folder = work / profiles / str(idx) / "1" / mode
        compare(work / timings / str(idx) / "1" / clean, folder)
        seconds, sizes = 0.0, {}
        with (folder / "log").open() as log:
            for line in log:
                fields = (
                    line.replace(",", " ").replace("[", " ").replace("]", " ").split()
                )
                if line.startswith("FLOW "):
                    date = tuple(fields[1:3])
                    seconds += float(fields[11])
                    sizes[date] = sizes.get(date, 0) + int(fields[-1])
                elif line.startswith("PROFILE "):
                    (
                        total,
                        wave,
                        early,
                        last,
                        erosion,
                        wq,
                        reports,
                        cfl,
                        arrival,
                        steps,
                        cells,
                        mobile,
                        sources,
                        alloc,
                    ) = map(int, fields[1:])
        times = [
            total,
            wave - early,
            early + last,
            erosion,
            wq,
            reports,
            total - wave - last - erosion - wq - reports,
        ]
        yield [
            mode,
            idx,
            *(round(t / 1e9, 6) for t in times),
            cfl,
            arrival,
            steps,
            round(seconds / steps, 5),
            cells,
            mobile,
            sources,
            alloc,
            sum(sizes.values()),
            max(sizes.values()),
        ]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        [
            "mode",
            "id",
            "total_s",
            "wave_s",
            "soil_s",
            "erosion_s",
            "wq_s",
            "report_s",
            "other_s",
            "cfl",
            "arrival_splits",
            "steps",
            "mean_dt_s",
            "cells",
            "mobile",
            "source_records",
            "allocations",
            "step_bytes",
            "max_day_bytes",
        ]
    )
    for pair in sys.argv[2:]:
        w.writerows(report(Path(sys.argv[1]), *pair.split(":")))
