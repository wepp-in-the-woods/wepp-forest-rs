"""Check branch probes against uninstrumented results. Preserve one record per hill."""
import csv
import json
import re
from pathlib import Path
from short import hills, z

def outputs(run):
    folder = run / "output"
    return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*") if f.is_file()}

rows = []
for arm in ["rect", "g2"]:
    for hill in hills:
        run = z / "runs/branches" / arm / str(hill)
        assert int((run / "status").read_text()) == 0
        observed = outputs(run)
        assert observed and observed == outputs(z / "runs/bound" / arm / str(hill))
        lines = re.findall(r"INCREMENTS (\[.*?\])", (run / "log").read_text())
        assert lines
        totals = list(map(sum, zip(*map(json.loads, lines), strict=True)))
        assert totals[0] == sum(totals[2:6])
        rows.append([arm, hill, *totals])
with Path(__file__).with_name("branches.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("geometry hill calls consecutive_same direct midpoint_cap midpoint accepted_for_newton iterations fallback".split())
    w.writerows(rows)
print("Total", list(map(sum, zip(*(row[2:] for row in rows), strict=True))))
