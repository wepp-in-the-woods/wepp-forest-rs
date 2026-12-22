"""Reduce scratch histories and verify the frozen comparison matrix."""

import cmath
import csv
import itertools
import math
import sys
from collections import defaultdict
from pathlib import Path

from run import HERE

GRIDS = [20, 40, 80, 160, 320, 640]
CLOCKS = [0.375, 0.75]
MODES = [1, 2, 4]
AMPS = [2.0**-i for i in (6, 8, 10, 12)]
STATIONS = range(1, 21)


def rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def save(path, data):
    with path.open("w") as f:
        writer = csv.DictWriter(f, list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def transfer(test, theta, c, s, j):
    # Rotate out the nondispersive phase including the periodic cell center.
    if test == "driven":
        response = c / (cmath.exp(1j * c * theta) - (1 - c))
        return theta * (c * s - j), (response * cmath.exp(1j * theta)) ** j
    response = 1 - c + c * cmath.exp(-1j * theta)
    return theta * (j - 0.5 - c * s), (response * cmath.exp(1j * c * theta)) ** s


def envelope(test, eps, theta, c, s):
    # Odd component after paired runs. See methods.md for the Taylor bound.
    driven = test == "driven"
    a = eps if driven else eps * math.sin(theta / 2) / (theta / 2)
    m = 1 - (1 - 1.5 * eps) ** (2 / 3) if driven else a
    assert c * math.sqrt(1 + m) < 1
    linear_tail = sys.float_info.epsilon if driven else 0
    return linear_tail + math.sqrt(2) * m**3 / a * (
        s * (s - 1) * c * c / (8 * math.sqrt(1 - m)) + s * c / (12 * (1 - m) ** 1.5)
    )


def degrees(z):
    return math.degrees(cmath.phase(z))


def wet(work, out):
    groups = defaultdict(list)
    samples = []
    seen = set()
    previous_phase = 0.0
    for r in rows(work / "wet.csv"):
        test = r["test"]
        n, mode, s, k = (int(r[key]) for key in ("n", "mode", "step", "station"))
        c, eps, dt, water = (
            float(r[key]) for key in ("c", "eps", "dt_s", "water_error")
        )
        time = "driven" if test == "driven" else str(s * c / n)
        seen.add((time, n, c, mode, eps, k))
        theta = math.tau * mode / n
        phase, pred = transfer(test, theta, c, s, k * n // 20)
        measured = complex(float(r["real"]), float(r["imag"])) * cmath.exp(-1j * phase)
        error = abs(measured - pred)
        bound = envelope(test, eps, theta, c, s)
        assert water <= 1e-7 and error <= bound, (r, measured, pred, error, bound)
        groups[test, eps].append(
            (
                error,
                abs(abs(pred) - abs(measured)),
                abs(degrees(measured / pred)),
                error / bound,
                water,
            )
        )
        if test == "driven" and k > 1:
            previous_phase += degrees(
                measured * cmath.exp(-1j * math.radians(previous_phase))
            )
        else:
            previous_phase = degrees(measured)
        if eps == AMPS[-1]:
            predicted_phase = previous_phase + degrees(pred / measured)
            assert predicted_phase * previous_phase > 0
            samples.append(
                {
                    "test": test,
                    "n": n,
                    "c": c,
                    "mode": mode,
                    "step": s,
                    "dt_s": dt,
                    "station": k,
                    "gain": abs(measured),
                    "pred_gain": abs(pred),
                    "phase_deg": previous_phase,
                    "pred_phase_deg": predicted_phase,
                    "complex_error": error,
                }
            )
    assert seen == set(
        itertools.product(
            ["0.15", "0.375", "0.75", "driven"], GRIDS, CLOCKS, MODES, AMPS, STATIONS
        )
    )
    assert sum(map(len, groups.values())) == len(seen)
    stats = []
    for test in ("periodic", "driven"):
        previous = None
        for eps in AMPS:
            values = groups[test, eps]
            err, gain, phase, ratio, water = map(max, zip(*values))
            stats.append(
                {
                    "test": test,
                    "eps": eps,
                    "count": len(values),
                    "max_error": err,
                    "previous_over_error": previous / err if previous else "",
                    "max_gain_error": gain,
                    "max_phase_error_deg": phase,
                    "max_fraction_of_bound": ratio,
                    "max_water_error": water,
                }
            )
            previous = err
    save(out / "wet.csv", samples)
    save(out / "errors.csv", stats)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
    wet(work, out)
