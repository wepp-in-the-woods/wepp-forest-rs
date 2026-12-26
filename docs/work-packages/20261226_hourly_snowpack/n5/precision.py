"""Compare a deposition segment against the original equation at 70 decimal digits."""

import sys
from decimal import Decimal, localcontext
from math import expm1, log1p
from pathlib import Path


def direct(x, u, a, b, p, t, d, k, q):
    # DEPC and DEPEQS in their source order.
    c = (
        d
        - (a * k * p * 2 * (q + u) / (p + 2))
        - ((b * k - 2 * a * k * q - t) * p / (p + 1))
    )
    slope = 2 * a * k
    return (
        (slope * p * (x + q) / (2 + p))
        + (p / (1 + p)) * (b * k - t - slope * q)
        + c * ((u + q) / (x + q)) ** (1 + p)
    )


def centered(x, u, a, b, p, t, d, k, q):
    slope = 2 * a * k
    c = d - (p / (1 + p)) * (slope * u + b * k - t - slope * (u + q) / (2 + p))
    return d + (
        slope * p / (2 + p) * (x - u) + c * expm1(-(1 + p) * log1p((x - u) / (u + q)))
    )


def check(s):
    floats = list(map(float, s.split()[1:]))
    u, _a, _b, p, _t, _d, _k, q = floats
    assert (q > 0 or q < -1) and p.is_integer()
    with localcontext() as ctx:
        ctx.prec = 70
        args = list(map(Decimal.from_float, floats))
        # Last 100 stations in the toe segment, and the region inlet.
        points = [u] + [i * 0.01 / 256 for i in range(25501, 25601)]
        assert min(points) == u
        errors = [[], []]
        for x in points:
            ref = direct(Decimal.from_float(x), *args)
            for series, rule in zip(errors, [direct, centered], strict=True):
                r = rule(x, *floats)
                series.append(float(abs(Decimal.from_float(r) - ref)))
        print(
            s,
            "\ntoe rate",
            float(ref),
            direct(1.0, *floats),
            centered(1.0, *floats),
            "\nmax rate errors",
            *map(max, errors),
        )
        assert max(errors[1]) < max(errors[0])


if __name__ == "__main__":
    for path in sys.argv[1:]:
        lines = Path(path).read_text().splitlines()
        check(next(s for s in lines if s.startswith("anchor ")))
