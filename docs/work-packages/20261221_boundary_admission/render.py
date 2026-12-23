"""Embed the plot and audited totals into one offline HTML document."""

import csv
import json
import sys
from pathlib import Path


def render(folder):
    values = json.loads((folder / "plot.json").read_text())
    values["totals"] = {}
    with (folder / "totals.csv").open() as f:
        for row in csv.DictReader(f):
            if row["clock"] == "64" or row["mode"] == "point":
                continue
            key = "-".join(row[field] for field in ("fixture", "mode", "n", "clock"))
            values["totals"][key] = {
                name: float(row[name])
                for name in (
                    "reference_m2_s",
                    "reference_potential_kg",
                    "above_m2_s",
                    "potential_kg",
                    "detached_kg",
                    "exported_kg",
                    "above_sections",
                    "exact_sections",
                    "toe_L1_over_V",
                    "nominal_s",
                )
            }
    with (folder / "sections.csv").open() as f:
        for row in csv.DictReader(f):
            if row["clock"] == "64" or row["section"] not in ("1", "8", "9", "20"):
                continue
            key = "-".join(row[field] for field in ("fixture", "mode", "n", "clock"))
            values["totals"][key].setdefault("peak", {})[row["section"]] = float(
                row["peak_Pa"]
            )
    assert all(len(t["peak"]) == 4 for t in values["totals"].values())
    assert len(values["series"]) == 144 and len(values["totals"]) == 192
    template = Path(__file__).with_name("view.in").read_text()
    assert template.count("/*DATA*/") == 1
    (folder / "admission.html").write_text(
        template.replace("/*DATA*/", json.dumps(values, separators=(",", ":")))
    )


if __name__ == "__main__":
    render(Path(sys.argv[1]))
