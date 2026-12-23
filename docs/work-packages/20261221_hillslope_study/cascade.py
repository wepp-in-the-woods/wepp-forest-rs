"""Iwagaki Case 4. Cumulative action solution independent of either volume update."""

import csv
import itertools
import sys
from pathlib import Path

import numpy as np

R = np.array([0.00108, 0.000638, 0.0008])
S = np.array([0.02, 0.015, 0.01])
T = 10.0
L = 8.0


def reference(m, alpha, times, n):
    # y=integral alpha^(-1/m) dx and H=alpha^(1/m) h make flux H^m.
    # At cutoff, optimize over characteristics staying in the segment
    # and those entering across the upstream boundary at time b.
    scale = alpha ** (1 / m)
    source = scale * R
    y0 = 0.0
    forcing = 0.0
    full = []
    flats = []
    for i, s in enumerate(source):
        span = L / scale[i]
        x = np.linspace(0, span, n + 1)
        local = (forcing + x * s) * T - s**m * T ** (m + 1) / (m + 1)
        uniform = local.copy()
        local[x < s ** (m - 1) * T**m] = np.inf
        if i == 0:
            steady = s ** (1 / m) * x ** (1 + 1 / m) / (1 + 1 / m)
            local = np.where(x <= s ** (m - 1) * T**m, steady, local)
            assert s ** (m - 1) * T**m < span
        else:
            b = np.linspace(T, 0, n + 1)
            start = source[i - 1] * b
            end = start + s * (T - b)
            travel = (end**m - start**m) / s
            assert travel.max() < span
            action = forcing * b - source[i - 1] ** m * b ** (m + 1) / (m + 1)
            action += (T - b) * (forcing - start**m) + m / (m + 1) / s * (
                end ** (m + 1) - start ** (m + 1)
            )
            # At the compression the two branches can have the same endpoint.
            k = travel.argmax() + 1
            incoming = np.interp(x, travel[:k], action[:k], right=np.inf)
            if k < len(b):
                other = np.interp(
                    x,
                    travel[k - 1 :][::-1],
                    action[k - 1 :][::-1],
                    left=np.inf,
                    right=np.inf,
                )
                incoming = np.minimum(incoming, other)
            local = np.minimum(local, incoming)
        assert np.isfinite(local).all() and np.all(np.diff(local) >= 0)
        flats.append(local == uniform)
        full.append((y0 + x, local))
        forcing += L * R[i]
        y0 += span
    y, u = np.concatenate(full, axis=1)
    cost = (m - 1) * ((y0 - y) / m) ** (m / (m - 1))
    # Minimize U(z,T)+dt*Legendre((y-z)/dt) after supply stops.
    cumulative = source[-1] ** m * times ** (m + 1) / (m + 1)
    temp = np.empty_like(cost)
    for k in np.flatnonzero(times > T):
        np.multiply(cost, (times[k] - T) ** (-1 / (m - 1)), out=temp)
        temp += u
        minimum = temp.min()
        # Add the analytical minimizer on every uniform-depth piece at
        # cutoff. Otherwise a flat crest acquires artificial numerical peaks.
        for i, (locations, values) in enumerate(full):
            height = source[i] * T
            z = y0 - (times[k] - T) * m * height ** (m - 1)
            j = np.searchsorted(locations, z)
            if 0 < j < len(values):
                at = locations[-1] - z
                flat = values[-1] - height * at
                if flats[i][j - 1] and flats[i][j]:
                    minimum = min(minimum, flat + (times[k] - T) * (m - 1) * height**m)
        cumulative[k] = forcing * T - minimum
    return np.diff(cumulative)


def volumes(m, alpha, times, n, c):
    # Independent monotone update with uniform source added at step close.
    power = alpha ** (1 / m)
    dx = L / n
    vmax = m * power.max() * ((power * R).max() * T) ** (m - 1)
    dt_max = c * dx / vmax
    a = np.repeat(alpha, n)
    rain = np.repeat(R, n)
    h = np.zeros(3 * n)
    out = []
    err = 0.0
    volume = L * sum(R) * T
    for x, y in itertools.pairwise(times):
        steps = int(np.ceil((y - x) / dt_max))
        dt = (y - x) / steps
        v = 0.0
        for _ in range(steps):
            q = a * h**m * dt
            v += q[-1]
            h -= q / dx
            assert h.min() >= 0
            h[1:] += q[:-1] / dx
            if x < T:
                h += rain * dt
        out.append(v)
        err = max(err, abs(h.sum() * dx + sum(out) - volume * min(1, y / T)) / volume)
    assert err <= 1e-7
    return np.array(out), err


def run(source, folder):
    with (source / "case4.csv").open() as f:
        actual = list(csv.DictReader(f))
    forest = np.array([float(actual[0][k]) for k in ("a1", "a2", "a3")])
    with (
        (folder / "cascade.csv").open("w") as f,
        (folder / "hydrographs.csv").open("w") as g,
    ):
        w = csv.writer(f, lineterminator="\n")
        a = csv.writer(g, lineterminator="\n")
        w.writerow(
            [
                "law",
                "method",
                "per_reach",
                "c",
                "peak_m2_s",
                "bin_end_s",
                "L1",
                "volume_m2",
                "remaining_m2",
                "water_error",
            ]
        )
        a.writerow(["law", "method", "per_reach", "c", "end_s", "q_m2_s"])
        for law, m, alpha, stop in [
            ("Manning", 5 / 3, np.sqrt(S) / 0.009, 100),
            ("Forest", 1.5, forest, 600),
        ]:
            times = np.arange(0.0, stop + 0.25, 0.25)
            supply = L * T * sum(R)
            ref = reference(m, alpha, times, 65536)

            def score(
                method, n, c, v, err, law=law, ref=ref, times=times, supply=supply
            ):
                assert min(v) >= 0 and sum(v) <= supply
                q = v / 0.25
                w.writerow(
                    [
                        law,
                        method,
                        n,
                        c,
                        max(q),
                        times[1 + q.argmax()],
                        abs(v - ref).sum() / supply,
                        v.sum(),
                        supply - v.sum(),
                        err,
                    ]
                )
                if n in [65536, 40, 160, 640] and c != 0.375:
                    a.writerows([law, method, n, c, t, r] for t, r in zip(times[1:], q))

            if law == "Forest":
                for n in [20, 40, 80, 160, 320, 640]:
                    for c in [0.75, 0.375]:
                        trial = [
                            r for r in actual if int(r["n"]) == n and float(r["c"]) == c
                        ]
                        assert all(
                            float(r["end_s"]) == t
                            for r, t in zip(trial, times[1:], strict=True)
                        )
                        score(
                            "W06",
                            n,
                            c,
                            np.array([float(r["bin_m2"]) for r in trial]),
                            max(float(r["error"]) for r in trial),
                        )
            score("action", 65536, "", ref, "")
            score("action", 16384, "", reference(m, alpha, times, 16384), "")
            for n in [20, 40, 80, 160, 320, 640]:
                for c in [0.75, 0.375]:
                    score("volume", n, c, *volumes(m, alpha, times, n, c))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
