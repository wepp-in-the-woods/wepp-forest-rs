"""Export a hillslope's daily terminal loads in kg for watershed input checks."""
import argparse
import csv
from datetime import date, timedelta
from itertools import groupby
import math
from pathlib import Path

IN = ("surface_in", "sediment_in", "lateral_in")
OUT = ("runoff", "sediment", "lateral_out")


def calendar(row):
    return date(*(int(row[k]) for k in ("year", "month", "day")))


def loads(rows):
    """Require contiguous days and one unbroken chain per species."""
    previous = layout = None
    pending = {}
    for day, group in groupby(rows, calendar):
        if previous and day != previous + timedelta(days=1):
            raise ValueError(f"nonconsecutive day {day}")
        previous = day
        jd = day.timetuple().tm_yday
        planes = {}
        for row in group:
            i, s = int(row["ofe"]), int(row["species"])
            if int(row["julian_day"]) != jd or (i, s) in planes or i <= 0 or s <= 0:
                raise ValueError((day, i, s))
            planes[i, s] = row
        count = max(i for i, _ in planes)
        species = sorted({s for _, s in planes})
        if species[:2] != [1, 2] or (layout and layout != (count, species)):
            raise ValueError(f"inconsistent OFEs or species on {day}")
        layout = count, species
        for s in species:
            carried = (0., 0., 0.)
            for i in range(1, count + 1):
                row = planes[i, s]
                area = float(row["area_ha"])
                if not (math.isfinite(area) and area > 0 and int(row["outlet"]) == (i == count)):
                    raise ValueError((day, i, s, "area or outlet"))
                # Midnight crossings belong to the receiving link until
                # accepted. These two fields already use kg across the face.
                closing = (float(row.get("pending_dissolved_kg", 0)),
                           float(row.get("pending_attached_kg", 0)), 0.)
                opening = pending.get((i, s), (0., 0., 0.))
                for field, sent, old, new in zip(IN, carried, opening, closing):
                    incoming = float(row[field]) * area
                    if (not all(math.isfinite(x) and x >= 0 for x in (incoming, new))
                            or not math.isclose(incoming + new, sent + old,
                                                rel_tol=1e-12, abs_tol=1e-12)):
                        raise ValueError((day, i, s, field, sent, old, incoming, new))
                pending[i, s] = closing
                carried = tuple(float(row[k]) * area for k in OUT)
                if any(not math.isfinite(v) or v < 0 for v in carried):
                    raise ValueError((day, i, s, carried))
            yield day.year, jd, s, *carried
    if previous is None:
        raise ValueError("empty ledger")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hillslope", type=int)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.hillslope <= 0:
        parser.error("hillslope must be positive")
    with args.ledger.open(newline="") as source:
        checked = list(loads(csv.DictReader(source)))
    with args.output.open("x", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(("hillslope", "year", "julian_day", "species", "runoff_kg",
                         "sediment_kg", "lateral_kg"))
        writer.writerows((args.hillslope, *row) for row in checked)
