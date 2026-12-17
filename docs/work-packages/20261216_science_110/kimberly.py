"""Screen USDA-ARS event summaries. Requires openpyxl. No P2 tuning."""
import collections
import csv
import hashlib
from pathlib import Path
import statistics
import sys

from openpyxl import load_workbook

SHA = "27ad8f0ecebb062eec819e0bf815e07e1f1f38312fa9141e78db4137fda99559"


def screen(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected USDA-ARS Figshare file 44526458")
    book = load_workbook(path, read_only=True, data_only=True)
    groups = collections.defaultdict(dict)
    for r in book["Irrigation Data"].iter_rows(min_row=6, values_only=True):
        if r[25] != 0:
            continue
        key = (r[0], r[1], r[6], r[7], r[9], r[10], r[12])
        location = r[3].upper()
        if location in groups[key]:
            raise ValueError(f"duplicate {key} {location}")
        groups[key][location] = r
    book.close()
    result = []
    for key, sites in sorted(groups.items()):
        if "BOT" not in sites:
            continue
        r = sites["BOT"]
        # 1 ha is 10,000 m². A depth of 1 mm on it gives 10 m³.
        kg_m = r[14] * r[4] / 10000
        mid = sites.get("MID")
        if mid:
            assert mid[4] < r[4] and mid[2] == r[2]
        result.append(dict(year=key[0], study=key[1], day=key[2], irrigation=key[3],
                           furrow=key[4], replicate=key[5], treatment=key[6], crop=r[2],
                           length_m=r[4], slope_pct=r[23], hours=r[24], advance_min=r[22],
                           in_mm=r[15], out_mm=r[16], kg_m=kg_m,
                           flow_weighted_g_L=r[14]/(10*r[16]) if r[16] > 0 else None,
                           mid_kg_m=mid[14]*mid[4]/10000 if mid else None))
    return result


if __name__ == "__main__":
    rows = screen(Path(sys.argv[1]))
    mid = [r for r in rows if r["mid_kg_m"] is not None]
    print(len(rows), "outlets,", len(mid), "pairs, outlet mass below mid in",
          sum(r["kg_m"] < r["mid_kg_m"] for r in mid))
    for name in ("slope_pct", "hours", "length_m", "in_mm", "out_mm", "kg_m", "flow_weighted_g_L"):
        values = [r[name] for r in rows if r[name] is not None]
        print(name, len(values), min(values), statistics.median(values), max(values))
    with Path(sys.argv[2]).open("w") as target:
        writer = csv.DictWriter(target, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
