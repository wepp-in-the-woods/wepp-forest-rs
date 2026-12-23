"""Use complete, positive daily increments at six-hour boundaries only."""

import csv
import itertools
import sys
from datetime import datetime, timedelta
from pathlib import Path

here = Path(__file__).resolve().parent
old = here.parents[1] / "20261222_s8_blackwood/calibration"
events = {
    "jan97": "1997-01-01",
    "dec05": "2005-12-31",
    "jan17": "2017-01-08",
    "apr18": "2018-04-07",
    "oct21": "2021-10-24",
}


def run(folder):
    rows = list(csv.DictReader((old / "storm/samples.csv").open()))
    with (here / "october.csv").open() as f:
        rows.extend(csv.DictReader(f))
    samples = {
        (r["event"], int(r["station"]), datetime.fromisoformat(r["time"])): round(
            float(r["prec_in"]) * 100
        )
        for r in rows
        if r["prec_in"]
    }
    lookup = []
    with (folder / "stations.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["event", "station", "selected"]
            + [f"h{i * 6}_hundredths_in" for i in range(9)]
        )
        for key, day in events.items():
            dt = datetime.fromisoformat(day)
            pattern = None
            for station in [848, 809, 724, 784]:
                values = [
                    samples.get((day, station, dt + timedelta(hours=6 * i)))
                    for i in range(9)
                ]
                valid = (
                    None not in values
                    and all(x <= y for x, y in itertools.pairwise(values))
                    and values[0] < values[4] < values[8]
                )
                use = valid and pattern is None
                if use:
                    pattern = [y - x for x, y in itertools.pairwise(values)]
                w.writerow([day, station, int(use), *values])
            assert pattern
            for i in range(4):
                date = dt + timedelta(days=i)
                parts = pattern[i * 4 : i * 4 + 4] if i < 2 else [0] * 4
                lookup.append(
                    f'({date.year},{date.timetuple().tm_yday})=>Some(("{key}",{i},[{",".join(str(a) + "." for a in parts)}])),'
                )
    (folder / "lookup").write_text("\n".join(lookup))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
