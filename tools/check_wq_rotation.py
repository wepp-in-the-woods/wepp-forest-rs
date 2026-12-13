"""Audit single-OFE ledgers from replay_wq.py --native ... --washington."""

import argparse
import csv
from datetime import date, timedelta
import math
from pathlib import Path

from replay_wq import key, read_rows


# Both Pullman decks use only mineral N products.
# Surface residue is internal in Rust. Native Forest has a soil + plant boundary.
INPUTS = "applied wet dry fixation".split()
OUTPUTS = "harvest gas runoff sediment lateral_out bottom decay".split()
INTERNAL = "uptake returned burial mineralized immobilized".split()
DECKS = {
    "pullman-soiln": (1, 30, 2),
    "pullman-stock": (1, 30, 2),
    "annual": (2005, 2007, 3),
    "silage": (2005, 2007, 3),
    "p_limited": (2017, 2017, 2),
    "indian_spray": (2017, 2017, 3),
}


def check_transfers(deck, row, prior):
    """Separate plant and mineral N balances can fail with a closed total."""
    idx = key(row)
    if idx[3] > 2:
        return
    entering = prior["plant"] if prior else 0.
    plant = math.fsum([entering, row["uptake"], row["fixation"], -row["harvest"],
                       -row["grazed"], -row["returned"], -row["plant"]])
    assert abs(plant) < 1e-10, (deck, idx, "plant", plant)
    if row["harvest"] and row["plant"] == 0:
        assert row["uptake"] == row["fixation"] == 0, (deck, idx)
        assert row["harvest"] <= entering, (deck, idx)
    if deck.startswith("pullman") and idx[3] == 1 and prior:
        # These decks have no organic applications. Count snow in the mineral
        # supply so snowfall and melt require no adjustment to daily inputs.
        change = math.fsum(row[k] - prior[k] for k in ("mobile", "ammonium", "snow"))
        net = math.fsum([row["applied"], row["wet"], row["dry"], row["mineralized"],
                         -row["immobilized"], -row["uptake"], -row["gas"],
                         -row["runoff"], -row["lateral_out"], -row["bottom"]])
        assert abs(change - net) < 1e-10, (deck, idx, "mineral N", change, net)


def budget(rows, native):
    opening = rows[0]["opening"]
    closing = rows[-1]["closing"]
    inputs = INPUTS if native else INPUTS + ["residue_added"]
    outputs = OUTPUTS if native else OUTPUTS + ["residue_removed", "grazed"]
    for row in rows:
        gain = math.fsum(row[k] for k in inputs)
        loss = math.fsum(row[k] for k in outputs)
        delta = math.fsum([row["opening"], gain, -loss, -row["closing"]])
        scale = max(1., row["opening"], row["closing"], gain, loss)
        # Forest tools/check_wepp_wq_budget.py uses mixed-precision tolerances.
        assert abs(delta) <= (2e-6 if native else 1e-12) * scale, (key(row), "daily", delta)
    fields = inputs + outputs + ([] if native else INTERNAL)
    totals = {k: math.fsum(r[k] for r in rows) for k in fields}
    sources = math.fsum(totals[k] for k in inputs)
    sinks = math.fsum(totals[k] for k in outputs)
    residual = math.fsum([opening, sources, -sinks, -closing])
    limit = (1e-5 if native else 1e-12) * max(1., opening + sources)
    assert abs(residual) <= limit, (key(rows[0]), residual, limit)
    return dict(opening=opening, closing=closing, change=closing-opening,
                inputs=sources, outputs=sinks, residual=residual, **totals)


def audit(folder, deck):
    start, end, species = DECKS[deck]
    ledgers = []
    for native in (True, False):
        path = folder / (deck + ("-native" if native else "")) / "ledger.csv"
        by_species = {s: [] for s in range(1, species+1)}
        for row in read_rows(path):
            plane, year, day, s = key(row)
            rows = by_species[s]
            expected = date(start, 1, 1) + timedelta(days=len(rows))
            assert (plane, year, day) == (1, expected.year, expected.timetuple().tm_yday), (deck, key(row))
            assert row["lateral_in"] == row.get("tile", 0.) == 0
            if not native:
                assert row["julian_day"] == day, (deck, key(row))
            if rows:
                assert row["opening"] == rows[-1]["closing"], (deck, key(row))
            if native:
                assert row["burial"] == 0, (deck, key(row))
            else:
                assert row["surface_in"] == row["sediment_in"] == 0
                check_transfers(deck, row, rows[-1] if rows else None)
            rows.append(row)
        days = (date(end+1, 1, 1) - date(start, 1, 1)).days
        assert all(len(rows) == days for rows in by_species.values()), deck
        ledgers.append(by_species)
    forest, rust = ledgers
    for s in forest:
        for a, b in zip(forest[s], rust[s], strict=True):
            for field in ("area_ha", "applied", "wet", "dry"):
                assert math.isclose(a[field], b[field], abs_tol=1e-6, rel_tol=1e-6), (deck, key(b), field)
        periods = [(start, end)]
        if deck.startswith("pullman"):
            periods.extend((i, i) for i in (1, 2, 3))
        for first, last in periods:
            for native, ledger in ((True, forest), (False, rust)):
                rows = [r for r in ledger[s] if first <= r["year"] <= last]
                yield dict(deck=deck, species=s, first=first, last=last, days=len(rows),
                           model="Forest" if native else "Rust", **budget(rows, native))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paired", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    results = [row for deck in DECKS for row in audit(args.paired, deck)]
    fields = dict.fromkeys(k for row in results for k in row)
    with args.output.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
