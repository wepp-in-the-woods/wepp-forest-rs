"""Reduce the two archived Blackwood GW7a histories without a model run."""

import csv
import hashlib
import sys
from datetime import date, timedelta
from math import fsum, isclose
from pathlib import Path

FIT = Path(__file__).resolve().parents[1] / "fit/results"
START = date(1980, 1, 1)
FIRST, LAST = date(1986, 2, 13), date(1986, 3, 11)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def reduce_case(folder, check):
    """Use external sources once. Repeated pickup is internal to the network."""
    name = check["run"]
    path = folder / "out/sediment_budget.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == check["budget_sha256"]
    rows = read(path)
    assert len(rows) == (date(1993, 1, 1) - START).days
    for i, row in enumerate(rows):
        day = START + timedelta(days=i)
        assert (int(row["year"]), int(row["day"])) == (
            day.year,
            day.timetuple().tm_yday,
        )
    stocks = {}
    for line in (folder / "route.log").read_text().splitlines():
        if "bed_hill_kg=" in line:
            fields = dict(word.split("=") for word in line.split())
            key = int(fields["channel_element"]), int(fields["class"])
            assert key not in stocks and 602 <= key[0] <= 916 and 1 <= key[1] <= 5
            stocks[key] = float(fields["bed_hill_kg"]), float(fields["bed_channel_kg"])
    hill, channel = [fsum(v) / 1000 for v in zip(*stocks.values(), strict=True)]
    assert isclose(hill + channel, float(check["final_bed_t"]), rel_tol=1e-10)

    def tonnes(records, key):
        return fsum(float(r[key + "_kg"]) for r in records) / 1000

    def change(records):
        return (
            tonnes(records, "hills")
            + tonnes(records, "detached")
            - tonnes(records, "outlet")
        )

    suspended = float(rows[-1]["closing_suspended_kg"]) / 1000
    assert isclose(change(rows), hill + channel + suspended, abs_tol=1e-8)
    total = tonnes(rows, "hills")
    annual = []
    for year in range(1980, 1993):
        part = [r for r in rows if int(r["year"]) == year]
        later = tonnes([r for r in rows if int(r["year"]) > year], "hills")
        annual.append(
            {
                "run": name,
                "year": year,
                "hill_input_t": tonnes(part, "hills"),
                "fresh_channel_t": tonnes(part, "detached"),
                "export_t": tonnes(part, "outlet"),
                "net_stock_change_t": change(part),
                "later_hill_input_t": later,
                "min_final_bed_from_hills_through_year_t": max(0, hill - later),
            }
        )
    end = (LAST - START).days + 1
    flood = rows[(FIRST - START).days : end]
    gauge = [
        r
        for r in read(FIT / "loads.csv")
        if FIRST <= date.fromisoformat(r["date"]) <= LAST
    ]
    assert len(gauge) == len(flood)
    column = "control" if name == "D100T30" else name
    assert isclose(
        tonnes(flood, "outlet"),
        fsum(float(r[column]) for r in gauge) / 1000,
        rel_tol=1e-10,
    )
    return annual, {
        "run": name,
        "hill_input_t": total,
        "bed_hill_t": hill,
        "bed_channel_t": channel,
        "bed_t": hill + channel,
        "hill_retained_pct": 100 * hill / total,
        "final_suspended_t": suspended,
        "hill_input_through_1986_03_11_t": tonnes(rows[:end], "hills"),
        "window_hill_input_t": tonnes(flood, "hills"),
        "window_channel_input_t": tonnes(flood, "detached"),
        "window_export_t": tonnes(flood, "outlet"),
        "window_observed_t": fsum(float(r["observed"]) for r in gauge) / 1000,
        "window_stock_change_t": change(flood),
    }


def main(root, dest):
    years, totals = [], []
    for name, stage in [("D100T30", "water"), ("K2settle06", "sediment")]:
        (check,) = [r for r in read(FIT / f"{stage}_checks.csv") if r["run"] == name]
        annual, summary = reduce_case(root / name, check)
        years.extend(annual)
        totals.append(summary)
    dest.mkdir(parents=True, exist_ok=True)
    for filename, records in [("annual", years), ("inventory", totals)]:
        with (dest / f"{filename}.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
