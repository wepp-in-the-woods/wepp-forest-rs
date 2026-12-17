"""Rescore raw daily flows without estimated days. Check the archived metrics separately."""

import csv
import math
import statistics
import sys
from datetime import date, timedelta
from hashlib import file_digest
from pathlib import Path


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def score(x, y):
    ratio = math.fsum(y) / math.fsum(x)
    original = statistics.mean(x)
    bias = 100 * (ratio - 1)
    kge = 1 - math.hypot(
        statistics.correlation(x, y) - 1,
        ratio - 1,
        statistics.stdev(y) / statistics.stdev(x) - 1,
    )
    nse = 1 - math.fsum((a - b) ** 2 for a, b in zip(x, y, strict=True)) / math.fsum(
        (a - original) ** 2 for a in x
    )
    return [bias, kge, nse]


def audit(work, dest):
    packages = Path(__file__).resolve().parents[4] / "work-packages"
    results = []
    for row in read(dest / "gauge.csv"):
        site, run = row["site"], row["run"]
        if site == "black":
            folder = work / "run/black" if run in ("BB", "paired") else work / "common"
            data = read(packages / "20261214_blackwood_hydrology/observed.csv")
            column = "q"
        else:
            folder = work / "run/cedar"
            data = read(packages / "20261214_cedar_calibration/frost/daily.csv")
            column = "Observed"
        dates = {
            r["date"]: r
            for r in data
            if row["start"] <= r["date"] <= row["end"] and r[column]
        }
        folder = (
            folder
            / ("beta" if run.startswith("B") else "rust")
            / ("beta" if run.endswith("B") else "rust")
        )
        if run.endswith("B"):
            src = folder / "output/ebe_pw0.txt"
            lines = src.read_text().splitlines()[9:]
            daily = {
                date(1979 + int(v[2]), int(v[1]), int(v[0])).isoformat(): float(v[4])
                for v in map(str.split, lines)
            }
        else:
            src = folder / "routed/water_events.csv"
            daily = {
                (
                    date(int(r["year"]), 1, 1) + timedelta(days=int(r["day"]) - 1)
                ).isoformat(): float(r["volume_m3"])
                for r in read(src)
            }
        with src.open("rb") as f:
            assert file_digest(f, "sha256").hexdigest() == next(
                r["output_sha256"]
                for r in read(dest / "routes.csv")
                if (r["site"], r["run"]) == (site, run)
            )
        assert len(dates) == int(row["days"])
        assert all(r["estimated"] in ("0", "1") for r in dates.values())
        for omit in (False, True):
            kept = [d for d, r in dates.items() if not omit or int(r["estimated"]) == 0]
            q = [float(dates[d][column]) for d in kept]
            modeled = [daily[d] / 86400 for d in kept]
            metrics = score(q, modeled)
            if not omit:
                for key, v in zip(["bias_pct", "kge", "nse"], metrics, strict=True):
                    assert math.isclose(v, float(row[key]), abs_tol=1e-10)
            else:
                assert ("1986-03-08" if site == "black" else "1999-11-25") in kept
                results.append(
                    [
                        site,
                        run,
                        len(dates) - len(kept),
                        len(kept),
                        math.fsum(q) * 86400,
                        math.fsum(modeled) * 86400,
                        *metrics,
                    ]
                )
    with (dest / "gauge_unflagged.csv").open("w") as f:
        output = csv.writer(f, lineterminator="\n")
        output.writerow(
            [
                "site",
                "run",
                "omitted",
                "days",
                "observed_m3",
                "volume_m3",
                "bias_pct",
                "kge",
                "nse",
            ]
        )
        output.writerows(results)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
