"""Independent decimal quadrature in closed form for linear active branches."""

import csv
import sys
from decimal import Decimal as D
from decimal import getcontext
from pathlib import Path

getcontext().prec = 70


def test(row):
    dt, kv, left, w, right, supply, room, q, h = map(D, row)

    def integrated(x, kh):
        # Integrate the trajectory around its steady state, after deficit fill.
        t = max(D(0), dt + min(x, D(0)) / supply)
        k = kv + kh
        if not k:
            return D(0), D(0)
        eq = supply / k
        water = eq * t + (max(x, D(0)) - eq) * (1 - (-k * t).exp()) / k
        return water * kv, water * kh

    l, c, r = [integrated(x, D(1))[1] for x in (left, w, right)]
    k = D(1)
    if c and (c - l) * (r - c) > 0:
        g = min(
            abs(c - l),
            abs(r - c),
            abs(r - l) / 4,
            abs(w - left) * (-(kv + 1) * dt).exp(),
        )
        k += g.copy_sign(c - l) / c
        if w > 0:
            k = max(k, min(D(1), (supply - room / dt - kv * w) / w))
    for actual, expected in zip([q, h], integrated(w, k), strict=True):
        assert abs(actual - expected) <= D(128) * (D(2) ** -52) * max(
            abs(w), supply * dt
        ), (row, actual, expected)
        if not expected:
            assert not actual


with Path(sys.argv[1]).open() as stream:
    rows = list(csv.reader(stream))[1:]
    assert len(rows) == 27
    for row in rows:
        test(row)
