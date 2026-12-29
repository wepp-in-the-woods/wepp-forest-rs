"""Reduce the four complete pass inventories and their generation hashes."""

import csv
import sys
from pathlib import Path

from bench import sha


def reduce(root, dest):
    totals = []
    for case in ["Rule", "D10", "D25", "Map"]:
        folder = root / case
        f = folder / "verified.csv"
        with f.open() as stream:
            rows = list(csv.DictReader(stream))

        def total(key, parse=int):
            return sum(parse(r[key]) for r in rows)

        def real(key):
            return total(key, float)

        recharge = real("recharge_m3")
        years = 24 if case == "Map" else 46
        totals.append(
            dict(
                deck=case,
                hills=len(rows),
                hill_days=total("days"),
                event_days=total("events"),
                area_m2=real("area_m2"),
                bottom_m3=recharge,
                mm_per_year=1000 * recharge / (real("area_m2") * years),
                old_bytes=total("old_bytes"),
                new_bytes=total("new_bytes"),
                verified_sha256=sha(f),
                receipt_sha256=sha(folder / "output/H.recharge.json"),
                control_sha256=sha(folder / "runs/pw0.run.toml"),
            )
        )
    with dest.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=totals[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(totals)


if __name__ == "__main__":
    reduce(*map(Path, sys.argv[1:]))
