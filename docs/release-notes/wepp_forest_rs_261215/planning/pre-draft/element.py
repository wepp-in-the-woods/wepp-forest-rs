"""Check terminal ELEMENT records at finer precision and preserve coverage gaps."""

import csv
import math
import subprocess
import sys
from datetime import date
from pathlib import Path

from basins import HASHES, checksum, env
from fields import rows
from hills import cases
from routing import save


def run(panel, src, exe, dest):
    stats = []
    assert checksum(exe) == HASHES["rust"]
    for name, r in cases(src):
        home = panel / name
        if any(
            (home / ver / "status").read_text() != "complete"
            for ver in ("beta", "rust")
        ):
            continue
        final = int(r["ofes"])
        data = {}
        with next((home / "beta/output").glob("*.element.dat")).open() as f:
            headers = next(f).split()
            assert headers[23] == "SedLeave"
            next(f)
            for line in f:
                v = line.split()
                if not v or not v[0].isdigit() or int(v[0]) != final:
                    continue
                day = date(int(v[3]) + int(r["first_year"]) - 1, int(v[2]), int(v[1]))
                key = int(v[3]), day.timetuple().tm_yday
                if key in data:
                    raise ValueError((name, key))
                data[key] = float(v[23])
        other = {
            (int(row["simulation_year"]), int(row["julian_day"])): float(
                row["sed_leave_kg_m"]
            )
            for row in rows(home / "rust/daily.csv")
            if int(row["ofe"]) == final
        }
        assert set(data) <= set(other)
        d = max(sorted(data), key=lambda k: abs(data[k] - other[k]))
        stats.append(
            {
                "case": name,
                "ofe": final,
                "beta_rows": len(data),
                "beta_sum_kg_m": math.fsum(data.values()),
                "rust_same_rows_kg_m": math.fsum(other[k] for k in data),
                "rust_other_rows_kg_m": math.fsum(
                    v for k, v in other.items() if k not in data
                ),
                "year": d[0] + int(r["first_year"]) - 1,
                "day": d[1],
                "beta_on_day": data[d],
                "rust_on_day": other[d],
                "max_abs": abs(data[d] - other[d]),
            }
        )
    save(dest / "element.csv", stats)
    h = panel / "tile/hourly"
    raw = subprocess.check_output(
        [exe, "run", "p2.run.toml", "--output", "element"], env=env, cwd=h / "rust/runs"
    )
    element = next(csv.DictReader(raw.decode().splitlines()))
    native = (h / "beta/output/H2.element.dat").read_text().splitlines()[2].split()
    water = (h / "beta/output/H2.wat.dat").read_text().splitlines()[28].split()
    daily = next(rows(h / "rust/daily.csv"))
    assert float(water[3]) == float(daily["precipitation_mm"]) == 3.87
    assert float(native[4]) == float(element["precipitation_mm"]) == 0
    assert int(native[1]) == int(element["julian_day"]) == 1


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
