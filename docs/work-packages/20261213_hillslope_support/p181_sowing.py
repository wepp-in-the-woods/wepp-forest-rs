"""Check P181 planting-only PTGRA calls with the scratch observer installed."""
from decimal import Decimal
from pathlib import Path
import sys


def check(log):
    text = log.read_text()
    if "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in text:
        raise ValueError("incomplete P181 replay")
    rows = [line.split() for line in text.splitlines() if line.strip().startswith("SOW_")]
    if len(rows) != 270:
        raise ValueError("expected 135 PTGRA call pairs")
    losses = {}
    for a, b in zip(rows[::2], rows[1::2]):
        assert a[0] == "SOW_IN" and b[0] == "SOW_OUT"
        assert a[1:10] == b[1:10] and a[2] not in a[6:10]
        key = tuple(map(int, a[1:4]))
        assert key not in losses
        x, y = [list(map(Decimal, row[10:])) for row in (a, b)]
        # VDMT and TLIVE are parallel measures. All live roots in this
        # fixture at these calls are in the shallow band tracked by RTM.
        assert x[0] == x[1] and x[2] == x[3] and x[4] == x[5] == 0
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
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(check(Path(sys.argv[1])))
