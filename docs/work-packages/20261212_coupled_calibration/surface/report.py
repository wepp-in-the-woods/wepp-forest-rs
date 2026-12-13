"""Report the first autumn limit and whole-history effects for the two one-OFE decks."""
import csv
from datetime import date, timedelta
from math import fsum
from pathlib import Path
import sys

sys.path.insert(0, str(Path("tools").resolve()))
from check_wepp_wq_budget import check


def rows(path, column):
    with path.open() as stream:
        data = [row for row in csv.DictReader(stream) if row[column] == "1"]
    assert len(data) == 1095
    for i, row in enumerate(data):
        assert row["ofe"] == "1"
        assert date(int(row["year"]), int(row["month"]), int(row["day"])) == date(2005, 1, 1) + timedelta(i)
    return data


def report(case, mode):
    folder = Path(f"{case}-{mode}")
    trace = {}
    for line in (folder / "log").read_text().splitlines():
        fields = line.split()
        if fields and fields[0] in ("OPEN", "POST", "CLOSE"):
            trace[int(fields[1]), int(fields[2]), fields[0]] = list(map(float, fields[3:]))
    assert len(trace) == 3285
    carbon = rows(folder / "carbon.csv", "layer")
    n = rows(folder / "ledger.csv", "species")
    if mode == "F":
        check(folder / "ledger.csv", date(2005, 1, 1), date(2007, 12, 31), 1, [1, 2, 3])
    else:
        assert max(abs(float(row["residual"])) for row in n) < 1e-10
    with (folder / "carbon.csv").open() as stream:
        root = fsum(float(row["root_c"]) for row in csv.DictReader(stream)
                    if row["year"] == "2006" and row["julian_day"] == "227")
    print(case, mode, *(f"{x:.8f}" for x in (
        trace[2005, 3, "OPEN"][0], trace[2005, 3, "POST"][0],
        trace[2005, 103, "POST"][0], float(carbon[102]["growth_c"]),
        trace[2005, 297, "OPEN"][0], trace[2005, 297, "POST"][5],
        trace[2005, 315, "POST"][5], root, fsum(float(row["harvest"]) for row in n))))
    return [float(row["growth_c"]) for row in carbon]


print("case mode openingNO3_3 postNO3_3 postNO3_103 growthC_103 openingNO3_297 plantN_297 plantN_315 rootC_227 harvestN")
for case in ("annual", "silage"):
    growth = {mode: report(case, mode) for mode in ("F", "R", "C", "H", "B", "S", "HB", "HS", "BS", "HBS")}
    left, right = growth["F"], growth["R"]
    peak = max(range(len(left)), key=lambda i: abs(left[i] - right[i]))
    print("Top microbial growth C totals", fsum(left), fsum(right),
          "peak", date(2005, 1, 1) + timedelta(peak), left[peak], right[peak])
