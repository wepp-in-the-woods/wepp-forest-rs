"""From the Rust root, pass the workspace holding both pairs of P2 replays."""
import ast
import csv
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

BINARY = Path("target/release/wepp-forest-rs")
AREA = 135.9 * 894
EPS = 2**-23
WORK = Path(sys.argv[1])


def history(path):
    with (path / "daily.csv").open() as rows:
        result = list(csv.DictReader(rows))
    assert [(int(r["ofe"]), int(r["simulation_year"]), int(r["julian_day"]))
            for r in result] == [(1, 1, day) for day in range(1, 366)]
    return result


def check_transport(root, rows):
    water = 0
    prior = None
    mass = [0.] * 5
    worst_water = worst_kg = 0
    for day in (150, 151, 152):
        trace = (root / f"day-{day}.txt").read_text()
        for record in trace.splitlines():
            if record.startswith("sediment ofe="):
                fields = dict(re.findall(r"(\w+)=(\[.*?\]|\S+)", record))
                if prior is not None:
                    assert fields["opening_kg"] == prior["closing_kg"]
                    for label in ("rill_m", "top_m"):
                        assert fields["initial_" + label] == prior[label]
                prior = fields
        delivered = 0
        exported = [0.] * 5
        for line in trace.splitlines():
            if not line.startswith("furrow_interval="):
                continue
            values = dict(re.findall(r"(\w+): ([^, }]+)", line))
            head, entry, outlet, closing = (float(values[k]) for k in
                                           ("head", "entry", "outlet", "closing"))
            delta = water + head - entry - outlet - closing
            worst_water = max(abs(delta), worst_water)
            assert abs(delta) <= 16 * math.ulp(0.06622517)
            water = closing
            delivered += outlet
            arrays = re.findall(r"_kg=(\[.*?\])", line)
            det, dep, out, end = map(ast.literal_eval, arrays)
            for k in range(5):
                lhs = mass[k] + det[k]
                rhs = dep[k] + out[k] + end[k]
                worst_kg = max(worst_kg, abs(lhs - rhs))
                assert abs(lhs - rhs) <= 16 * math.ulp(max(lhs, rhs))
                assert min(det[k], dep[k], out[k], end[k]) >= 0
                assert outlet or not out[k]
                exported[k] += out[k]
            mass = end
        print(root.parent.name, root.name, day, "closing m", water,
              "closing kg", sum(mass), "export kg", sum(exported))
        r = rows[day - 1]
        assert math.isclose(delivered * 1000, float(r["irrigation_runoff_mm"]), rel_tol=3*EPS)
        assert math.isclose(sum(exported)/894, float(r["sed_leave_kg_m"]), rel_tol=128*2**-52)
        if day == 150 and root.name == "furrow-late":
            assert water > 0 and min(mass) > 0
    assert water == 0 and sum(mass) == 0
    print("max interval residual m and kg", worst_water, worst_kg)


def check_output(root, rows):
    # Reindex the hillslope as 1 to give the pass to the single-link reader.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        deck = root / "readback.run.toml"
        deck.write_text((root / "p2.run.toml").read_text().replace(
            "hillslope_id = 2", "hillslope_id = 1").replace("H2.hbp", "H1.hbp"))
        subprocess.run([BINARY, "hillslopes", tmp / "output", deck], check=True)
        example = Path("examples/run-files")
        network = tmp / "pw0.run.toml"
        network.write_text((example / network.name).read_text().replace(
            '"pw0.str"', f'"{example.resolve()}/pw0.str"'))
        result = subprocess.check_output([BINARY, "pass-boundary", network], text=True)
        boundary = list(csv.DictReader(result.splitlines()))
        assert len(boundary) == 365

        def parquet(name):
            table = pq.read_table(tmp / "output/interchange" / f"H.{name}.parquet")
            return {r["julian"]: {k.lower(): v for k, v in r.items()} for r in table.to_pylist()}

        wat, element, passes = map(parquet, ["wat", "element", "pass"])
        assert len(wat) == len(passes) == 365
        for day, (row, link) in enumerate(zip(rows, boundary), 1):
            assert int(link["day"]) == day and link["year"] == "1"
            assert math.isclose(wat[day]["irr"], float(row["irrigation_mm"]), rel_tol=3*EPS)
            q = float(row["runoff_mm"])
            assert math.isclose(wat[day]["q"], q, rel_tol=2*EPS)
            if q > 0:
                e = element[day]
                assert math.isclose(e["peakro"], float(row["peak_mm_h"]), rel_tol=3*EPS)
                assert e["sedleave"] == float(row["sed_leave_kg_m"])
            if float(link["surface_m3"]) > 0:
                assert math.isclose(q * AREA / 1000, float(link["surface_m3"]), rel_tol=8*EPS)
                assert math.isclose(float(row["sed_leave_kg_m"]) * 894,
                                    float(link["sediment_kg"]), rel_tol=8*EPS, abs_tol=1e-9)
            if root.name == "furrow-late" and day in (150, 151):
                assert float(link["sediment_kg"]) > 0
                print("reader", day, link["surface_m3"], link["sediment_kg"],
                      "physical det/dep kg", passes[day]["tdet"], passes[day]["tdep"])


with (WORK / "comparisons.csv").open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["balance", "schedule", "field", "parent_sum", "revised_sum",
                     "first_change_day", "max_gap_day", "parent_on_day", "revised_on_day",
                     "max_absolute_gap"])
    for suffix in ("", "-daily"):
        for folder in sorted((WORK / ("revised" + suffix)).iterdir()):
            old = history(WORK / ("parent" + suffix) / folder.name)
            new = history(folder)
            for key in ("irrigation_mm", "runoff_mm", "irrigation_runoff_mm",
                        "sed_leave_kg_m", "peak_mm_h", "storage_change_mm"):
                if key not in old[0]:
                    continue
                x, y = ([float(r[key]) for r in data] for data in (old, new))
                gaps = [abs(a-b) for a, b in zip(x, y)]
                i = gaps.index(max(gaps))
                first = next((j for j, gap in enumerate(gaps, 1) if gap), "")
                writer.writerow(["daily" if suffix else "hourly", folder.name, key,
                                 math.fsum(x), math.fsum(y), first, i+1 if first else "",
                                 x[i], y[i], gaps[i]])
            if "storage_change_mm" in new[0]:
                errors = []
                for row in new:
                    supply = sum(float(row[k + "_mm"]) for k in
                                 ("precipitation", "irrigation", "surface_runon", "subsurface_runon"))
                    spent = sum(float(row[k + "_mm"]) for k in
                                ("qofe", "lateral_flow", "tile", "transpiration", "evaporation",
                                 "deep_percolation", "winter_trace", "storage_change"))
                    errors.append(supply - spent)
                    # REAL stock, up to 24 updates and ten summed soil layers.
                    scale = abs(float(row["soil_water_total_mm"])) + supply
                    assert abs(errors[-1]) < (24 + 10) * EPS * scale
                print("water mm", folder.name, max(map(abs, errors)), math.fsum(errors))
            if folder.name in ("furrow-early", "furrow-late"):
                check_transport(folder, new)
            check_output(folder, new)
