"""Check the dry hourly trial with independent crossings, energy integration and standard mode."""

import sys
from math import expm1
from pathlib import Path

import numpy as np
import pandas as pd
from analysis import experiments
from energy import CP, LF, hour, slope
from melt_trace import HERE, KEY, SITES


def boundaries():
    # Test the phase boundary implied by one hour of warming.
    k = 0.15
    for s in [5.0, 500.0]:
        start = -3.0
        q = -k * start / expm1(k * LF / (CP * s))
        for signed in [
            np.nextafter(q, 0.0),
            q,
            np.nextafter(q, np.inf),
            0.0,
            -q,
            2 * q,
        ]:
            t, m = hour(s, start, signed, k)
            assert t <= 0 and m >= 0 and (t == 0 or m == 0)
            if signed <= 0:
                assert m == 0
            if signed == 2 * q:
                assert m > 0
        for q0 in [np.nextafter(s, 0.0), s, np.nextafter(s, np.inf)]:
            assert hour(s, 0.0, q0, k) == (0.0, min(s, q0))
        assert hour(s, 0.0, -1.0, k)[0] < 0
    assert hour(0.0, 0.0, 1.0, k) == (0.0, 0.0)


def check(z):
    # Invert the temperature endpoint by bisection. Integrate q0-kT by
    # independent Gauss-Legendre quadrature until thaw, then q0 until exhaustion.
    y = z.groupby(KEY, sort=False)
    s = y.feedback_swe.shift().fillna(z.opening).to_numpy()
    t = y.feedback_c.shift().fillna(z.ice_c).to_numpy()
    q = z.signed.to_numpy()
    k = slope(z.wind.to_numpy(), z.cover.to_numpy())
    capacity = s * CP / LF
    tau = np.divide(capacity, k)
    eq = q / k
    live = s > 0

    def temp(h):
        return eq + (t - eq) * np.exp(-h / np.where(live, tau, 1.0))

    left = np.zeros(len(z))
    right = np.ones(len(z))
    for _ in range(np.finfo(float).nmant + 1):
        mid = (left + right) / 2
        below = temp(mid) < 0
        left[below] = mid[below]
        right[~below] = mid[~below]
    rise = np.where(live & (q > 0), right, np.where(live, 1.0, 0.0))
    ref = np.where(live, np.minimum(temp(1.0), 0.0), 0.0)
    melted = np.where(live, np.minimum(s, np.maximum(0, q) * (1 - rise)), 0.0)
    latent = np.where(live, np.minimum(np.maximum(q, 0) * (1 - rise), s), 0.0)
    nodes, weights = np.polynomial.legendre.leggauss(32)
    heat = (
        sum(w * (q - k * temp(rise * (1 + u) / 2)) for u, w in zip(nodes, weights))
        * rise
        / 2
    )
    residual = heat + latent - capacity * (z.feedback_c - t) - z.feedback
    scale = np.maximum.reduce([np.ones(len(z)), abs(eq), abs(t)])
    eps = np.finfo(float).eps
    assert (abs(z.feedback_c - ref) <= 128 * eps * scale).all()
    assert (
        abs(z.feedback - melted) <= 128 * eps * (1 + abs(q) + capacity * scale)
    ).all()
    assert (abs(residual) <= 512 * eps * (1 + abs(q) + capacity * scale)).all()
    assert (abs(z.feedback_swe + z.feedback - s) <= 8 * eps * (1 + z.opening)).all()
    return {
        "hours": len(z),
        "max_heat_mm": abs(residual).max(),
        "max_temp_c": abs(ref - z.feedback_c).max(),
        "max_release_mm": abs(z.feedback - melted).max(),
        "min_temp_c": z.feedback_c.min(),
        "bare": int((~live).sum()),
    }


if __name__ == "__main__":
    boundaries()
    root = Path(sys.argv[1])
    x = pd.read_parquet(root / "hours.parquet")
    y = experiments(root, standard=True)
    assert x[[*KEY, "time"]].equals(y[[*KEY, "time"]])
    rows = []
    for s in SITES:
        a = x[x.site == s]
        b = y[y.site == s]
        row = check(a)
        rows.append(
            {
                "site": s,
                **row,
                "max_standard_mm": abs(a.feedback - b.feedback).max(),
                "max_standard_c": abs(a.feedback_c - b.feedback_c).max(),
                "max_event_mm": abs(
                    a.groupby(KEY).feedback.sum() - b.groupby(KEY).feedback.sum()
                ).max(),
            }
        )
    print(pd.DataFrame(rows).to_string(index=False))
    pd.DataFrame(rows).to_csv(HERE / "checks.csv", index=False, float_format="%.10g")
