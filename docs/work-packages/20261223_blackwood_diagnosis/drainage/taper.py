"""Screen the proposed ratio taper against the S12 shallow inputs. No flow simulation."""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

runs = Path(sys.argv[1]) / "P25/full/distributed/runs"
with Path(__file__).with_name("hills.csv").open() as f:
    hills = [r for r in csv.DictReader(f) if r["model"] == "D" and r["period"] == "outside"]
basin = sum(float(r["area_m2"]) for r in hills)
groups = defaultdict(list)
for row in hills:
    if row["input_depth_mm"] != "400":
        continue
    stem = runs / ("p" + row["hill"])
    slope = stem.with_suffix(".slp").read_text().splitlines()
    width = float(slope[2].split()[1])
    areas = [width * float(line.split()[1]) for line in slope[3::2]]
    assert len(areas) == int(row["ofes"])
    assert abs(sum(areas) - float(row["area_m2"])) < 0.01  # printed area, m²
    horizons = []
    i = 0
    for line in stem.with_suffix(".sol").read_text().splitlines():
        fields = line.split()
        if len(fields) == 11 and fields[0][0].isdigit():
            assert float(fields[3]) == 25
            horizons.append((float(fields[0]), float(fields[2])))
        if line.startswith("1 ") and len(fields) == 3:
            assert horizons[-1][0] == 400 and 200 in dict(horizons)
            groups[tuple(horizons)].append(areas[i])
            horizons.clear()
            i += 1
    assert i == len(areas) and not horizons


def lateral(profile, top, bottom):
    # Integrate Ks times the illustrative ratio on each overlapping source interval.
    length = 200  # mm, illustrative e-folding depth
    total = 0
    a = top
    for end, ks in profile + ((600, profile[-1][1]),):
        b = min(end, bottom)
        if b > a:
            excess = 24 * length * (math.exp(-a / length) - math.exp(-b / length))
            total += ks * (b - a + excess)
            a = b
    assert a == bottom
    return total / (bottom - top)


out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["bottoms_mm", "source_ks_mm_h", "ofes", "area_m2", "basin_pct",
              "kh_0_100", "kh_100_200", "kh_200_400", "kh_400_600"])
for profile, areas in sorted(groups.items()):
    layers = [(0, 100), (100, 200), (200, 400), (400, 600)]
    values = [lateral(profile, a, b) for a, b in layers]
    out.writerow([" ".join(f"{v:g}" for v in col) for col in zip(*profile)]
                 + [len(areas), round(sum(areas), 4), round(sum(areas) / basin * 100, 6)]
                 + [round(k, 4) for k in values])
