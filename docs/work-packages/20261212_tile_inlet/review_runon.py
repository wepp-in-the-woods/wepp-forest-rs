"""Recheck Forest B2 tables and compare matched event water across scratch soils."""
import csv
from datetime import date, timedelta
from math import fsum, isclose
from pathlib import Path
import sys

from outlets import read_flows

EVENTS = ("2017-04-05", "2017-05-04", "2017-07-10")


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def archive(root):
    assert len(read(root / "calibration/training.csv")) == 81
    zones = read(root / "field-zones/results.csv")
    assert len(zones) == 11
    print("wet areas, April 5-7, April and July tile mm")
    for row in zones:
        if row["case"].startswith("wet_"):
            print(row["case"], *(row[k] for k in ("april5_7_tile_mm", "april_tile_mm", "july_tile_mm")))
        else:
            assert float(row["april_tile_mm"]) == 0
    intensity = [r for r in read(root / "intensity/windows.csv") if r["period"] == "April 5-7"]
    assert len(intensity) == 10 and all(float(r["tile"]) == 0 for r in intensity)
    for key in ("runoff", "comparison"):
        print("intensity maximum", key, max(float(r[key]) for r in intensity))
    soils = read(root / "soil-outlet/scores.csv")
    assert len(soils) == 32
    for key in ("event_outlet", "event_tile", "event_runoff"):
        print("soil maximum", key, max(float(r[key]) for r in soils))
    print("soil maximum simultaneous tile + runoff",
          max(float(r["event_tile"])+float(r["event_runoff"]) for r in soils))
    daily = read(root / "mixed-outlet/daily-comparison.csv")
    assert len(daily) == 1096
    for k in ("tile", "tile_plus_share", "tile_plus_all"):
        total = fsum(float(r[k]) for r in daily)
        table = read(root / "mixed-outlet/series-scores.csv")
        reported = next(float(r["modeled_mm"]) for r in table
                        if r["period"] == "Full record" and r["comparison"] == k)
        assert isclose(total, reported, abs_tol=.0006)
        print(k, "full-period mm", total)


def main():
    forest, cache, study, dest = map(Path, sys.argv[1:])
    region = forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
    archive(region / "replay")
    obs = {d: (p, q, other) for d, p, q, other in read_flows(cache)}
    cases = [r for r in read(study / "soil.csv") if r["group"] == "all"]
    assert len(cases) == 24
    with dest.open("x") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("texture bed_mm_h tile_K mode start rain_mm B2_mm B4_mm tile_mm runoff_mm "
                        "tile_plus_all_mm remaining_gap_mm".split())
        for r in cases:
            config = [r[k] for k in ("texture", "bed_mm_h", "tile_K", "mode")]
            path = study / "-".join(config[:3]) / config[3] / "daily.csv"
            series = {}
            for i, day in enumerate(read(path)):
                d = date(2014, 1, 1)+timedelta(days=i)
                assert (int(day["ofe"]), int(day["simulation_year"])+2013, int(day["julian_day"])) == (
                    1, d.year, d.timetuple().tm_yday)
                series[d] = day
            assert len(series) == 1826
            for start in EVENTS:
                days = [date.fromisoformat(start)+timedelta(days=i) for i in range(3)]
                assert all(abs(float(series[d]["precipitation_mm"])-float(obs[d][0])) < .0051 for d in days)
                rain, b2, b4 = (sum(obs[d][i] for d in days) for i in range(3))
                tile, runoff = (fsum(float(series[d][k]) for d in days) for k in ("tile_mm", "qofe_mm"))
                assert min(tile, runoff) >= 0
                combined = tile+runoff
                writer.writerow([*config, start, rain, b2, b4, round(tile, 6), round(runoff, 6),
                                 round(combined, 6), round(max(0., float(b2)-combined), 6)])


if __name__ == "__main__":
    main()
