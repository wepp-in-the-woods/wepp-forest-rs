"""Check eight day-one histories and the paired serial sample. Must run with asserts."""

import concurrent.futures
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

from capture import HERE, compare, execute

W = HERE.parent / "20261221_conservative_water_state"
sys.path.insert(0, str(W))
from balances import CASES, history, windows
from consumers import checks, prepare, stage_control


def daily(w, idx):
    for mode in ["plain", "control", "fixed", "reuse"]:
        folder = w / "daily" / str(idx) / mode
        assert execute(w, folder, idx, mode, daily=True)[-1]


def verify(w, out):
    with tempfile.TemporaryDirectory() as temp:
        results = []
        for mode in ["fixed", "reuse"]:
            cmd, run, env = prepare(w, Path(temp) / mode, 1, mode, daily=True)
            cmd[-1] = stage_control(run, csv_view="harvest")
            results.append(
                subprocess.run(
                    cmd, cwd=run.parent, env=env, capture_output=True, check=True
                ).stdout
            )
        assert results[0] == results[1] and b"cutting" in results[0]
        (out / "harvest.csv").write_bytes(results[0])
    with (
        (out / "budgets.csv").open("w") as f,
        (out / "chemistry.csv").open("w") as g,
        tempfile.TemporaryDirectory() as temp,
    ):
        checks.evidence.work = Path(temp)
        with (W / "budgets.csv").open() as prev:
            first, *old = csv.reader(prev)
        c = csv.writer(f, lineterminator="\n")
        c.writerow(first)
        d = csv.writer(g, lineterminator="\n")
        d.writerow((W / "chemistry.csv").read_text().splitlines()[0].split(",")[1:])
        for idx in CASES:
            h = w / "hist" / str(idx)
            for a, b in [
                ("plain", "control"),
                ("fixed", "reuse"),
                ("reuse", "observed"),
            ]:
                compare(h / a, h / b)
                if b != "observed":
                    p = w / "daily" / str(idx)
                    assert (p / a / "out").read_bytes() == (p / b / "out").read_bytes()
            n = int(CASES[idx]["ofes"])
            rows = list(history(h / "observed", idx, [32] * n))
            windows(idx, "reuse", rows, c, None)
            if CASES[idx]["wq_config"]:
                p = Path(temp) / str(idx)
                p.mkdir()
                for label, source in [("control", "fixed"), ("trial", "observed")]:
                    (p / (label + ".wq.csv")).symlink_to(h / source / "budget.csv")
                checks.evidence.chemistry(idx, d)
            print(idx, len(rows), flush=True)
    with (out / "budgets.csv").open() as f:
        next(f)
        assert sorted(csv.reader(f)) == sorted(
            [i, "reuse", *r] for i, m, *r in old if m == "fixed"
        )


def baseline(w, out):
    def wall(file):
        with file.open() as f:
            return {
                (r["id"], r["mode"], int(r["rep"])): float(r["wall_s"])
                for r in csv.DictReader(f)
                if r["complete"] == "True" and r["exit"] == "0"
            }

    old = wall(HERE.parent / "20261221_hydrology_architecture/base.csv")
    current = wall(w / "serial/raw.csv")
    with (out / "baseline.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "reuse_over_plain", "stage1_over_reuse"])
        for idx in dict.fromkeys(i for i, _, _ in current):
            writer.writerow(
                [
                    idx,
                    median(
                        current[idx, "reuse", k] / current[idx, "plain", k]
                        for k in (1, 2, 3)
                    ),
                    median(
                        old[idx, "trial", k] / current[idx, "reuse", k]
                        for k in (1, 2, 3)
                    ),
                ]
            )


def scores(w, out):
    baseline(w, out)
    with (out / "scores.csv").open("w") as f:
        c = csv.writer(f, lineterminator="\n")
        c.writerow(
            [
                "series",
                "id",
                "build",
                "median_s",
                "cpu_s",
                "peak_KiB",
                "min_ratio",
                "median_ratio",
                "max_ratio",
                "paired_speedup",
            ]
        )
        for name in ("serial", "common"):
            file = out / (name + ".csv")
            file.write_bytes((w / name / "raw.csv").read_bytes())
            with file.open() as raw:
                data = list(csv.DictReader(raw))
            assert all(r["complete"] == "True" and r["exit"] == "0" for r in data)
            values = {(r["id"], r["mode"], int(r["rep"])): r for r in data}
            for m in ("native", "plain", "fixed", "reuse"):
                medians = []
                total = base = worst = 0
                for idx in dict.fromkeys(r["id"] for r in data):

                    def col(mode, key="wall_s", values=values, idx=idx):
                        return [float(values[idx, mode, k][key]) for k in (1, 2, 3)]

                    wall = col(m)
                    pairs = [x / y for x, y in zip(wall, col("native"))]
                    total += sum(wall)
                    base += sum(col("native"))
                    worst = max(worst, *pairs)
                    medians.append(median(pairs))
                    speed = median(x / y for x, y in zip(col("fixed"), wall))
                    c.writerow(
                        [
                            name,
                            idx,
                            m,
                            median(wall),
                            median(col(m, "cpu_s")),
                            int(max(col(m, "rss_kib"))),
                            min(pairs),
                            median(pairs),
                            max(pairs),
                            speed,
                        ]
                    )
                print(
                    name,
                    m,
                    "median, nearest-rank p95, worst pair, pooled",
                    median(medians),
                    sorted(medians)[math.ceil(0.95 * len(medians)) - 1],
                    worst,
                    total / base,
                    flush=True,
                )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use assertions")
    w = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    if sys.argv[3:] == ["daily"]:
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda i: daily(w, i), CASES))
    else:
        scores(w, out)
        verify(w, out)
