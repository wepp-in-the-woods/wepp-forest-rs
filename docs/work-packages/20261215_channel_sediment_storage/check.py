"""Independent bookkeeping example in kg, with prescribed transfers, no rate law."""

import csv
import sys
from fractions import Fraction
from pathlib import Path

ORIGINS = ("initial", "hill", "substrate")


def step(stock, incoming, fresh, release, settling):
    """Mobilize from opening stock only. Mix the throughflow by origin."""
    opening = sum(stock)
    if min(*stock, *incoming, fresh, release, settling) < 0 or release > opening:
        raise ValueError("invalid stock, source or release")
    mobile = [m * release / opening if opening else Fraction(0) for m in stock]
    load = [a + b + c for a, b, c in zip(incoming, mobile, (0, 0, fresh), strict=True)]
    if settling > sum(load):
        raise ValueError("deposition exceeds supply")
    deposit = [x * settling / sum(load) if sum(load) else Fraction(0) for x in load]
    closing = [a - b + c for a, b, c in zip(stock, mobile, deposit, strict=True)]
    export = [a - b for a, b in zip(load, deposit, strict=True)]
    for j in range(3):
        assert (
            stock[j] + incoming[j] + (fresh if j == 2 else 0) == closing[j] + export[j]
        )
    return closing, export, mobile, deposit


def check_empty_start():
    # A 99.1 cold start has no loose mass. Fresh detachment can still
    # supply throughflow and create a deposit for a later step.
    empty = [Fraction(0)] * len(ORIGINS)
    bed, out, released, deposit = step(empty, empty, 2, 0, 1)
    assert bed == deposit == out == [0, 0, 1] and released == empty
    end, out, released, deposit = step(bed, empty, 0, 1, 0)
    assert end == deposit == empty and out == released == [0, 0, 1]


def run():
    check_empty_start()
    # One class and reach. Transfers specified by hand to isolate accounting.
    stock = list(map(Fraction, [6, 0, 0]))
    exported = [Fraction(0)] * 3
    rows = []
    for name, hill, fresh, release, settling in [
        ("pulse", 8, 2, 0, 5),
        ("dry", 0, 0, 0, 0),
        ("flush", 0, 0, 11, 0),
        ("exhausted", 0, 0, 0, 0),
    ]:
        incoming = list(map(Fraction, [0, hill, 0]))
        end, out, remob, dep = step(stock, incoming, fresh, release, settling)
        for j, origin in enumerate(ORIGINS):
            rows.append(
                [
                    name,
                    origin,
                    stock[j],
                    incoming[j],
                    fresh if j == 2 else 0,
                    remob[j],
                    dep[j],
                    out[j],
                    end[j],
                ]
            )
            exported[j] += out[j]
        stock = end
    assert exported == [6, 8, 2] and sum(stock) == 0
    for args in [(0, 1, 0), (0, 0, 1), (1, 1, 1)]:
        try:
            step(stock, stock, *args)
        except ValueError:
            continue
        raise AssertionError("accepted impossible transfer")
    with Path(sys.argv[1]).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "step",
                "origin",
                "opening_kg",
                "input_kg",
                "fresh_kg",
                "remobilized_kg",
                "deposited_kg",
                "export_kg",
                "closing_kg",
            ]
        )
        writer.writerows(rows)


if __name__ == "__main__":
    run()
