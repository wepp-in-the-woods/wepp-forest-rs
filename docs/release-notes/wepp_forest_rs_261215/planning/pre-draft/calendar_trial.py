"""Check the H080 date-handling component across a common, leap and common year."""

import csv
import datetime as dt
import math
import shutil
import sys
from pathlib import Path

from basins import HASHES, checksum, execute
from routing import save

start = dt.date(2003, 1, 1)
end = dt.date(2005, 12, 31)
dates = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
wet = {
    dt.date(year, month, day)
    for year, month, day in [
        (2003, 1, 1),
        (2004, 1, 2),
        (2004, 2, 29),
        (2004, 12, 31),
        (2005, 1, 3),
    ]
}


def inputs(base, dest):
    shutil.copytree(base, dest)
    cli = (dest / "p1.cli").read_text().splitlines()
    head = cli[:15]
    parts = head[4].split()
    assert parts[4:6] == ["1", "1"]
    parts[4:6] = ["2003", "3"]
    head[4] = " ".join(parts)
    for day in dates:
        rain = "80.0 1.30 0.10 3.10" if day in wet else "0 0 0 0"
        head.append(
            f"{day.day} {day.month} {day.year} {rain} 15.0 8.0 174. 4.4 234. -18.1"
        )
    for name in ("p1", "pw0"):
        (dest / f"{name}.cli").write_text("\n".join(head) + "\n")
        path = dest / f"{name}.run"
        lines = path.read_text().splitlines()
        lines[lines.index(f"{name}.sol") + 2] = "3"
        path.write_text("\n".join(lines) + "\n")
        toml = dest / f"{name}.run.toml"
        toml.write_text(toml.read_text().replace("years = 1", "years = 3"))
    man = dest / "pw0.man"
    parts = man.read_text().splitlines()
    parts[2] = "3"
    parts[-3] = "3"
    parts += parts[-2:] * 2
    man.write_text("\n".join(parts) + "\n")


def run(src, binaries, scratch):
    for name, identity in HASHES.items():
        assert checksum(binaries / name) == identity
    base = scratch / "source"
    inputs(src, base)
    for producer in ("beta", "rust", "paired"):
        stage = scratch / producer
        runs = stage / "runs"
        shutil.copytree(base, runs)
        out = stage / "output"
        out.mkdir()
        extra = [] if producer == "paired" else ["--forest-sources"]
        if producer == "beta":
            code = execute(
                binaries / "beta_hill", [], runs, stage / "hill.log", runs / "p1.run"
            )
            assert "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (
                stage / "hill.log"
            ).read_text(errors="replace")
        else:
            code = execute(
                binaries / "rust",
                ["write-pass", "p1.run.toml", "1", *extra],
                runs,
                stage / "hill.log",
                target=out / "H1.hbp",
            )
        assert code == 0
        code = execute(
            binaries / "rust",
            ["pass-boundary", "pw0.run.toml", *extra],
            runs,
            stage / "boundary.log",
            target=stage / "boundary.csv",
        )
        assert code == 0
        for router in ["rust"] if producer == "paired" else ["beta", "rust"]:
            dest = stage / router
            shutil.copytree(base, dest / "runs")
            shutil.copytree(out, dest / "output")
            if router == "beta":
                code = execute(
                    binaries / "beta",
                    [],
                    dest / "runs",
                    dest / "route.log",
                    dest / "runs/pw0.run",
                )
                assert "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" in (
                    dest / "route.log"
                ).read_text(errors="replace")
            else:
                code = execute(
                    binaries / "rust",
                    [
                        "watershed",
                        "pw0.run.toml",
                        dest / "routed",
                        "--threads",
                        "2",
                        *extra,
                    ],
                    dest / "runs",
                    dest / "route.log",
                )
            assert code == 0


def key(r):
    return dt.date(int(r["year"]), 1, 1) + dt.timedelta(days=int(r["day"]) - 1)


def check(scratch):
    report = []
    for producer in ("beta", "rust", "paired"):
        stage = scratch / producer
        with (stage / "boundary.csv").open() as f:
            rows = list(csv.DictReader(f))
        assert [key(r) for r in rows] == dates
        assert all(int(r["element"]) == 2 and int(r["hill"]) == 1 for r in rows)
        surface = {key(r): float(r["surface_m3"]) for r in rows}
        assert {d for d, v in surface.items() if v > 0} == wet
        for router in ["rust"] if producer == "paired" else ["beta", "rust"]:
            dest = stage / router
            digest = checksum(stage / "output/H1.hbp")
            assert checksum(dest / "output/H1.hbp") == digest
            if router == "beta":
                daily = (dest / "output/ebe_pw0.txt").read_text().splitlines()[9:]
                series = [
                    (
                        dt.date(start.year + int(r[2]) - 1, int(r[1]), int(r[0])),
                        float(r[5]),
                        float(r[4]),
                    )
                    for r in map(str.split, daily)
                ]
            else:
                with (dest / "routed/water_events.csv").open() as f:
                    series = [
                        (key(r), float(r["peak_m3_s"]), float(r["volume_m3"]))
                        for r in csv.DictReader(f)
                    ]
            assert [day for day, _, _ in series] == dates
            assert all(
                math.isfinite(p) and math.isfinite(q) and p >= 0 and q >= 0
                for _, p, q in series
            )
            peaks = {day: p for day, p, _ in series}
            assert set(sorted(peaks, key=peaks.get, reverse=True)[: len(wet)]) == wet
            dry_peak = max(peaks[d] for d in dates if d not in wet)
            assert min(peaks[d] for d in wet) > dry_peak
            for d in sorted(wet):
                report.append(
                    {
                        "producer": producer,
                        "router": router,
                        "days": len(series),
                        "date": d.isoformat(),
                        "surface_m3": surface[d],
                        "peak_m3_s": peaks[d],
                        "largest_off_date_peak_m3_s": dry_peak,
                        "outlet_total_m3": math.fsum(q for _, _, q in series),
                        "pass_sha256": digest,
                    }
                )
    save(scratch / "calendar.csv", report)


if __name__ == "__main__":
    source, binaries, work = (Path(x).resolve() for x in sys.argv[1:])
    work.mkdir()
    run(source, binaries, work)
    check(work)
