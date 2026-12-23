"""Read diagnostics from the instrumented parent and compare the native length rule."""

import csv
import json
import math
import subprocess
import sys
from pathlib import Path


def fields(line):
    return {
        k: float(v)
        for k, v in (item.split("=") for item in line.split(" inputs=")[0].split()[1:])
    }


def main(work, output):
    rows = []
    with (Path(__file__).resolve().parents[1] / "standard-pilot.csv").open() as pilot:
        for case in csv.DictReader(pilot):
            if case["outcome"] != "export_without_flow":
                continue
            hill = case["hill"]
            lines = (work / f"trace{hill}.log").read_text().splitlines()
            x, y = map(fields, lines[-3:-1])
            assert (
                lines[-1]
                == "hour {hour} exported {standard_export_kg_m} kg/m without flow on OFE {ofe}, {year} day {julian_day}".format(
                    **case
                )
            )
            assert x["effective"] > x["length"] and y["export"] == 0
            fractions = json.loads(
                lines[-3].split("inflow_fractions: Some(")[1].split(")")[0]
            )
            assert len(fractions) == 5 and min(fractions) >= 0
            assert math.isclose(sum(fractions), 1.0, rel_tol=1e-13)
            supply = x["incoming"] * x["width"] + y["det"]
            assert math.isclose(supply, y["dep"], rel_tol=1e-13)
            row = {k: case[k] for k in ["hill", "year", "julian_day", "hour", "ofe"]}
            row.update(
                length_m=x["length"],
                mixed_length_m=x["effective"],
                qin_m2_s=x["qin"],
                incoming_kg_m=x["incoming"],
                width_m=x["width"],
                mixed_export_kg_m=x["export"],
                corrected_export_kg_m=y["export"],
                corrected_det_kg=y["det"],
                corrected_dep_kg=y["dep"],
                residual_kg=supply - y["dep"],
            )
            for i, fraction in enumerate(fractions, 1):
                row[f"incoming_class_{i}_kg"] = fraction * x["incoming"] * x["width"]
            rows.append(row)
    inputs = "".join("{hill} {length_m} {qin_m2_s}\n".format(**r) for r in rows)
    result = subprocess.run(
        [work / "native/src/length"],
        input=inputs,
        capture_output=True,
        text=True,
        check=True,
    )
    for line, row in zip(result.stdout.splitlines(), rows, strict=True):
        hill, _, qostar = line.split()
        assert hill == row["hill"] and float(qostar) == -1
        row["forest_qostar"] = float(qostar)
    with output.open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
