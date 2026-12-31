"""Independent 70-digit limits and projected midpoint solution."""

import sys
from decimal import Decimal as D
from decimal import getcontext
from pathlib import Path

import numpy as np
import pandas as pd

getcontext().prec = 70


def linear(row):
    w, i, t, v, h, q, r = map(D, row[1:])
    wait = -min(w, D(0)) / i if i else D(0)
    t = max(0, t - wait)
    w = max(0, w)
    k = v + h
    end = w + i * t if not k else w * (-k * t).exp() + i * (1 - (-k * t).exp()) / k
    for rate, actual in [(v, q), (h, r)]:
        expected = (w + i * t - end) * rate / k if k else 0
        assert (
            abs(expected - actual) <= 8 * D.from_float(np.finfo(float).eps) * expected
        ), (actual, expected)
    return [*row[1:], float(end)]


def independent(c, n):
    # Midpoint fluxes. Truncate lower credit to remaining space after
    # both actual debits. Spill any upper excess after crediting rain.
    dt = 1 / n
    u = 20.0
    z = 19.0 if c == 2 else 0.0
    down = side = leak = toe = spill = 0.0
    for hour in range(6):
        rain = [8.0, 10.0, 16.0, 10.0][c] if hour < 3 else 0.0
        v, h, b, l = [
            (2.5, 3, 0, 0),
            (2.5, 3, 0, 0),
            ((20, 5, 0.3, 2) if hour < 2 else (12, 8, 0.6, 6)),
            (10, 3, 0, 0),
        ][c]

        def advance(a, x, t, u, z, b=b, l=l, v=v, h=h, rain=rain):
            base = min(x / 24, b) * t
            lateral = x * l * t / 20
            q = min(a * v * t / 30, 20 - z + base + lateral)
            r = a * h * t / 30
            return u + rain * t - q - r, z + q - base - lateral, q, r, base, lateral

        for _ in range(n):
            a, x, *_ = advance(u, z, dt / 2, u, z)
            u, z, q, r, p, s = advance(min(30, a), x, dt, u, z)
            spill += max(0, u - 30)
            u = min(30, u)
            down += q
            side += r
            leak += p
            toe += s
    return np.array([u, z, down, side, leak, toe, spill])


def main(work):
    ref = []
    rows = []
    bench = []
    for c in range(4):
        runs = []
        for n in [256, 512, 1024, 2048, 4096, 8192, 16384]:
            runs.append(independent(c, n))
            rows.append([c, n, *runs[-1]])
        assert abs(np.diff(runs[-3:], axis=0)).max() < 1e-5
        ref.append(runs[-1])
    names = ["upper", "lower", "down", "side", "basal", "toe", "spill"]
    pd.DataFrame(rows, columns=["case", "steps", *names]).to_csv(
        work / "ref.csv", index=False, float_format="%.12g"
    )
    exact = []
    for line in (work / "out").read_text().splitlines():
        row = line.split(",")
        if row[0] == "linear":
            exact.append(linear(row))
            continue
        c, m, n = map(int, row[1:4])
        y = np.array(row[4:-1], float)
        assert min(y) >= 0
        a, z, q, r, b, s, o = y
        residual = max(
            abs(20 + [24, 30, 48, 30][c] - q - r - o - a),
            abs((19 if c == 2 else 0) + q - b - s - z),
        )
        assert residual < 6 * n * 16 * np.spacing(68.0)
        bench.append([c, m, n, *y, residual, max(abs(y - ref[c])), int(row[-1])])
    pd.DataFrame(
        exact, columns=["w", "i", "dt", "kv", "kh", "down", "side", "end"]
    ).to_csv(work / "linear.csv", index=False)
    x = pd.DataFrame(
        bench, columns=["case", "method", "steps", *names, "residual", "error", "ns"]
    )
    x.to_csv(work / "trials.csv", index=False, float_format="%.12g")
    print(x.groupby(["steps", "method"]).error.max().unstack().round(6))
    print(x.query("method==0").groupby("steps").ns.median())
    assert x.query("method==0 and steps>=8").error.max() < 0.01


if __name__ == "__main__":
    main(Path(sys.argv[1]))
