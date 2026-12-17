"""Compare field-study endpoints with the definitions in the Washington verifier."""

import csv
import itertools
import re
import statistics
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from basins import HASHES, checksum, env


def rows(p):
    with p.open() as f:
        yield from csv.DictReader(f)


def day(r):
    return date(*(int(r[k]) for k in ("year", "month", "day")))


def profile(n, sample):
    if n == "wilke-season":
        return sample in [date(2023, 4, 19), date(2024, 4, 15)]
    if n.startswith("pullman"):
        return 16 <= sample.year <= 29 and (
            (sample.month == 8 and sample.year % 3 in (1, 2))
            or (sample.month == 3 and sample.day == 15 and sample.year % 3 == 2)
        )
    return sample in (date(2017, 5, 5), date(2017, 8, 29), date(2017, 12, 31))


def compute(n, root, binary, work):
    orig = root / "wq" / n
    tmp = work / n
    tmp.mkdir()
    runs = orig / "rust/runs"
    with (tmp / "crop.csv").open("wb") as f:
        subprocess.run(
            [binary, "run", "p2.run.toml", "--output", "harvest"],
            cwd=runs,
            stdout=f,
            env=dict(
                env,
                WEPP_WQ_CONFIG="p2.wq",
                WEPP_WQ_BUDGET_FILE=str(tmp / "ledger.csv"),
                WEPP_WQ_LAYER_FILE=str(tmp / "layers.csv"),
            ),
            check=True,
        )
    assert checksum(tmp / "ledger.csv") == checksum(orig / "rust/ledger.csv")
    out = []
    for program in ("beta", "rust"):
        ledger = orig / program / "ledger.csv"
        harvest = {
            day(r): float(r["harvest"])
            for r in rows(ledger)
            if r["species"] == "1" and float(r["harvest"]) > 0
        }
        if program == "beta":
            grain = re.findall(
                r"Crop Type #\s*(\d+).*?yield=\s*([\d.]+)",
                (orig / "beta/output/yield.txt").read_text(),
            )
            yield_by_day = {
                d: float(y) for d, (_, y) in zip(harvest, grain, strict=True)
            }
            crop = {d: int(k) for d, (k, _) in zip(harvest, grain, strict=True)}
        else:
            start = next(rows(ledger))
            crop = {
                date(int(start["year"]) + int(r["simulation_year"]) - 1, 1, 1)
                + timedelta(days=int(r["julian_day"]) - 1): int(r["crop_type"])
                for r in rows(tmp / "crop.csv")
                if r["operation"] == "grain"
            }
            yield_by_day = {
                date(int(start["year"]) + int(r["simulation_year"]) - 1, 1, 1)
                + timedelta(days=int(r["julian_day"]) - 1): float(r["harvested_kg_m2"])
                for r in rows(tmp / "crop.csv")
                if r["operation"] == "grain"
            }
        assert set(harvest) == set(yield_by_day), (
            n,
            program,
            len(harvest),
            len(yield_by_day),
        )

        def layers(program=program):
            if program == "beta":
                with (orig / "beta/runs/p2.wq.dailyChemicals.txt").open() as f:
                    headers = next(f).split()
                    next(f)
                    edges = None
                    for line in f:
                        if edges is None:
                            edges = dict(
                                zip(
                                    headers,
                                    (m.end() for m in re.finditer(r"\S+", line)),
                                    strict=True,
                                )
                            )
                        y, m, d, _o, l = map(int, line[:38].split())
                        sample = date(y, m, d)
                        if not profile(n, sample) and n != "indian":
                            continue
                        yield (
                            sample,
                            l,
                            *(
                                float(line[edges[k] - 8 : edges[k]])
                                for k in [
                                    "BOTTOM-DEPTH",
                                    "NITRATE-N",
                                    "AMMONIUM-N",
                                    "TEMPERATURE",
                                ]
                            ),
                        )
            else:
                for row in rows(tmp / "layers.csv"):
                    if row["species"] != "1":
                        continue
                    sample = day(row)
                    if not profile(n, sample) and n != "indian":
                        continue
                    yield (
                        sample,
                        int(row["layer"]),
                        *(
                            float(row[k])
                            for k in ["bottom_mm", "mobile", "ammonium", "temp_c"]
                        ),
                    )

        bounds = (
            [0, 304.8, 609.6, 914.4, 1219.2]
            if n == "wilke-season"
            else [0, 1000 if n == "indian" else 1500]
        )
        masses = {}
        temps = []
        for t, l, bottom, nitrate, ammonium, temp in layers():
            if l == 1:
                top = 0
            if n == "indian" and l == 1 and date(2017, 5, 5) <= t <= date(2017, 8, 29):
                assert abs(bottom - 100) < 0.001
                temps.append(temp)
            if profile(n, t):
                stock = masses.setdefault(t, [0.0] * (len(bounds) - 1))
                for i, (a, b) in enumerate(itertools.pairwise(bounds)):
                    stock[i] += (
                        nitrate * max(0, min(bottom, b) - max(top, a)) / (bottom - top)
                    )
                if l == 10:
                    assert bottom + 0.001 >= bounds[-1]
            top = bottom

        def record(what, period, unit, value, count, program=program):
            out.append([n, program, what, period, unit, format(value, ".11g"), count])

        if n == "indian":
            assert len(temps) == 117
            record(
                "mean_top_100mm_temp",
                "2017-05-05 to 2017-08-29",
                "deg_C",
                statistics.mean(temps),
                len(temps),
            )
        for t, stock in masses.items():
            record("nitrate_to_" + str(bounds[-1]) + "mm", t, "kg_N_ha", sum(stock), 1)
            if n == "wilke-season":
                record("nitrate_0_to_2ft", t, "kg_N_ha", sum(stock[:2]), 1)
                record("nitrate_2_to_4ft", t, "kg_N_ha", sum(stock[2:]), 1)
        for t, v in harvest.items():
            record("grain_N", t, "kg_N_ha", v, 1)
            record("grain_mass", t, "kg_ha", yield_by_day[t] * 10000, 1)
            if n.startswith("pullman"):
                assert crop[t] == 1 + (t.year - 1) % 3
            if n != "indian" and crop[t] in (1, 2):
                record(
                    "wheat_yield",
                    t,
                    "bu_ac",
                    yield_by_day[t] * 10000 / (52.2 * 1.12085116),
                    1,
                )
        if n.startswith("pullman"):
            for crop, mod in [("winter", 1), ("spring", 2)]:
                dates = [d for d in harvest if d.year >= 16 and d.year % 3 == mod]
                assert len(dates) == 5
                record(
                    "mean_grain_N",
                    crop,
                    "kg_N_ha",
                    statistics.mean(harvest[t] for t in dates),
                    5,
                )
                record(
                    "mean_wheat_yield",
                    crop,
                    "bu_ac",
                    statistics.mean(
                        yield_by_day[t] * 10000 / (52.2 * 1.12085116) for t in dates
                    ),
                    5,
                )
                record(
                    "median_nitrate_to_1500mm",
                    crop,
                    "kg_N_ha",
                    statistics.median(masses[t][0] for t in dates),
                    5,
                )
            spring = [s[0] for d, s in masses.items() if d.month == 3]
            assert len(spring) == 5
            record(
                "median_nitrate_to_1500mm",
                "March",
                "kg_N_ha",
                statistics.median(spring),
                5,
            )
    return out


if __name__ == "__main__":
    panel, binary, work = (Path(x).resolve() for x in sys.argv[1:])
    assert checksum(binary) == HASHES["rust"]
    work.mkdir()
    with (work / "fields.csv").open("w") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["site", "version", "quantity", "period", "unit", "value", "n"])
        for n in ["indian", "wilke-season", "pullman-stock", "pullman-soiln"]:
            table.writerows(compute(n, panel, binary, work))
