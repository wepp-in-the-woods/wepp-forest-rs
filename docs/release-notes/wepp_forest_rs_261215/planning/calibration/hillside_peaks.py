"""Align final-section water, peak rate and sediment by date in the release runs."""

import csv
import math
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "pre-draft/data"
CASES = [
    "forest2006/forest-loam",
    "forest2006/high-sev-fire-loam",
    "forest2006/high-sev-fire-clay-loam",
    "roads/mcminnville",
    "agriculture/alfalfa-with-cuttings",
]


def rows(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def extract(panel):
    totals = []
    selected = []
    for case in CASES:
        (info,) = [r for r in rows(DATA / "panel.csv") if r["case"] == case]
        assert info["balance"] == "hourly" and info["event_read"] == "complete"
        first = int(info["start"])
        end = int(info["ofes"])
        folder = panel / case
        beta = {}
        rust = {}
        with next((folder / "beta/output").glob("*.element.dat")).open() as f:
            for labels in (["Runoff", "PeakRO", "SedLeave"], ["mm", "mm/h", "kg/m"]):
                head = next(f).split()
                assert [head[i] for i in (5, 7, 23)] == labels
            for line in f:
                r = line.split()
                if not r or r[0] != str(end):
                    continue
                day = date(first + int(r[3]) - 1, int(r[2]), int(r[1]))
                assert day not in beta
                beta[day] = tuple(float(r[i]) for i in (5, 7, 23))
        for r in rows(folder / "rust/daily.csv"):
            if r["ofe"] == str(end):
                day = date(first + int(r["simulation_year"]) - 1, 1, 1) + timedelta(
                    days=int(r["julian_day"]) - 1
                )
                assert day not in rust
                rust[day] = tuple(
                    float(r[k]) for k in ("runoff_mm", "peak_mm_h", "sed_leave_kg_m")
                )
        assert set(beta) <= set(rust)
        assert len(rust) * end == int(info["matched"])
        (water,) = [
            r
            for r in rows(DATA / "water.csv")
            if r["case"] == case
            and r["ofe"] == str(end)
            and r["quantity"] == "runoff_mm"
        ]
        (sediment,) = [r for r in rows(DATA / "element.csv") if r["case"] == case]
        assert len(beta) == int(sediment["beta_rows"])
        days = {max(beta, key=lambda d: abs(beta[d][2] - rust[d][2]))}
        for version, data in [("beta", beta), ("rust", rust)]:
            assert all(
                v >= 0 and math.isfinite(v) for row in data.values() for v in row
            )
            peak = max(data, key=lambda d: data[d][1])
            days.update([peak, max(data, key=lambda d: data[d][2])])
            mass = math.fsum(r[2] for r in data.values())
            expected = (
                float(sediment["beta_sum_kg_m"])
                if version == "beta"
                else float(sediment["rust_same_rows_kg_m"])
                + float(sediment["rust_other_rows_kg_m"])
            )
            assert math.isclose(expected, mass)
            totals.append(
                {
                    "case": case,
                    "model": version,
                    "ofe": end,
                    "days": len(rust),
                    "peak_rows": len(data),
                    "runoff_mm": water[version],
                    "peak_mm_h": data[peak][1],
                    "peak_date": peak,
                    "sediment_kg_m": mass,
                }
            )
        if first == 2020:
            days.add(date(2020, 3, 11))
        for day in sorted(days):
            for version, data in [("beta", beta), ("rust", rust)]:
                if day in data:
                    q, rate, mass = data[day]
                    selected.append(
                        {
                            "case": case,
                            "date": day,
                            "model": version,
                            "runoff_mm": q,
                            "peak_mm_h": rate,
                            "sediment_kg_m": mass,
                        }
                    )
    for name, results in [("hillsides", totals), ("peak_days", selected)]:
        with (HERE / f"{name}.csv").open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
