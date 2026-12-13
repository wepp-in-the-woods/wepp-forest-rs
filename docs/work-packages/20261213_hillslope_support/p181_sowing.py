"""Check P181 planting-only PTGRA calls with the scratch observer installed."""
import csv
from decimal import Decimal
from pathlib import Path
import sys


def check(log, rust=None):
    text = log.read_text()
    if "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in text:
        raise ValueError("incomplete P181 replay")
    rows = [line.split() for line in text.splitlines() if line.strip().startswith("SOW_")]
    if len(rows) != 270:
        raise ValueError("expected 135 PTGRA call pairs")
    losses = {}
    live = set()
    for a, b in zip(rows[::2], rows[1::2]):
        assert a[0] == "SOW_IN" and b[0] == "SOW_OUT"
        assert a[1:10] == b[1:10] and a[2] not in a[6:10]
        key = tuple(map(int, a[1:4]))
        assert key not in losses
        x, y = [list(map(Decimal, row[10:])) for row in (a, b)]
        # VDMT and TLIVE are parallel measures. All live roots in this
        # fixture at these calls are in the shallow band tracked by RTM.
        assert x[0] == x[1] and x[2] == x[3] and x[4] == x[5] == 0
        if x[0] or x[2]:
            live.add(key)
        shoot = x[0] - y[0] - sum(y[i] - x[i] for i in (6, 7, 8))
        root = x[2] - y[2] - (y[9] - x[9])
        losses[key] = shoot, root
    failures = {k: v for k, v in losses.items() if max(map(abs, v)) > Decimal("1e-7")}
    print(f"calls={len(losses)} unbalanced={len(failures)}")
    if failures:
        first = next(iter(failures))
        worst = max(failures, key=lambda k: abs(sum(failures[k])))
        for label, k in (("first", first), ("largest", worst)):
            print(label, "year/day/OFE", *k, "shoot/root kg/m²", *losses[k])
        print("summed shoot/root gaps", *(sum(v) for v in zip(*losses.values())))
    if rust:
        seen, occupied = set(), set()
        with rust.open() as stream:
            for row in csv.reader(stream):
                ofe, year, day = map(int, row[:3])
                key = year, day, ofe
                assert key in losses and key not in seen
                seen.add(key)
                shoot, s0, s1, root, r0, r1 = map(Decimal, row[3:])
                if shoot or root:
                    occupied.add(key)
                assert abs(shoot - (s1 - s0)) <= Decimal("1e-7"), key
                assert abs(root - (r1 - r0)) <= Decimal("1e-7"), key
        assert seen == losses.keys() and occupied == live
        print(f"paired={len(seen)} occupied={len(live)}")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(check(*map(Path, sys.argv[1:])))
