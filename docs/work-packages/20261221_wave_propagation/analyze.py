"""Reduce scratch histories and verify the frozen comparison matrix."""

import cmath
import csv
import itertools
import math
import sys
from collections import defaultdict
from pathlib import Path

from run import ADMIT, HERE, read_plane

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
        return theta * (c * s - j), response * cmath.exp(1j * theta), j
    response = 1 - c + c * cmath.exp(-1j * theta)
    return theta * (j - 0.5 - c * s), response * cmath.exp(1j * c * theta), s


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
        phase, unit, count = transfer(test, theta, c, s, k * n // 20)
        pred = unit**count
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
            predicted_phase = count * degrees(unit)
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


FIXTURES = ["loaded", "quarter", "long"]
METHODS = ["exact", "pred", "actual"]


def dry(work, out):
    volume = read_plane()["volume_m3"]
    archived = {
        (
            r["fixture"],
            int(r["n"]),
            int(r["clock"]) / 1000,
            int(r["section"]),
            r["mode"],
        ): r
        for r in rows(ADMIT / "sections.csv")
    }
    cases = defaultdict(list)
    sections = []
    delta = defaultdict(float)
    ties = 0
    for raw in rows(work / "dry.csv"):
        fixture = raw.pop("fixture")
        r = {name: float(v) for name, v in raw.items()}
        n, c, k = r["n"], r["c"], r["section"]
        key = fixture, n, c, k
        for tag, mode in [("actual", "flux"), ("exact", "all")]:
            old = archived[*key, mode]
            assert r["step_s"] == float(old["nominal_s"]) and r["steps"] == int(
                old["steps"]
            )
            # Imposed contacts are now summed face first. Bound two possible
            # summation orders of nonnegative terms by their operation counts.
            terms = r["steps"] * (n // 20)
            for suffix, label in [
                ("m2_s", "above_m2_s"),
                ("kg", "potential_kg"),
                ("m3", "history_m3"),
            ]:
                x, y = r[f"{tag}_{suffix}"], float(old[label])
                assert (x > 0) == (y > 0)
                assert abs(x - y) <= 2 * terms * math.ulp(1.0) * max(x, y)
                delta[tag + "_" + suffix] = max(delta[tag + "_" + suffix], abs(x - y))
                if tag == "actual" and suffix != "m3":
                    assert x == y
        flux = archived[*key, "flux"]
        assert r["actual_peak_m3_s"] == float(flux["q_peak_m3_s"])
        assert (
            r["actual_lower_m3"] <= float(flux["prefront_m3"]) <= r["actual_early_m3"]
        )
        ties += r["actual_early_m3"] != float(flux["prefront_m3"])
        for m in ["actual", "pred"]:
            assert (
                r[m + "_lower_m3"] <= r[m + "_early_m3"] <= r[m + "_upper_m3"] <= volume
            )
        assert abs(r["actual_exact_l1"] - float(flux["L1_over_V"])) <= 1e-7
        assert all(r[s] <= 1e-7 for s in ["closure", "water_error", "kernel_error"])
        assert all((r[m + "_kg"] > 0) == (r[m + "_m2_s"] > 0) for m in METHODS)
        if fixture == "long":
            assert all(r[m + "_m2_s"] == 0 for m in METHODS)
        cases[fixture, n, c].append(r)
        sections.append({"fixture": fixture, **raw})
    print("changed front ties", ties, "largest archival differences", dict(delta))
    assert set(cases) == set(itertools.product(FIXTURES, GRIDS, CLOCKS))
    totals = []
    for (fixture, n, c), group in cases.items():
        assert [r["section"] for r in group] == list(STATIONS)
        stats = {"fixture": fixture, "n": int(n), "c": c}
        for m in METHODS:
            for suffix in ["_kg", "_m2_s"]:
                stats[m + suffix] = math.fsum(r[m + suffix] for r in group)
            stats[m + "_active"] = sum(r[m + "_kg"] > 0 for r in group)
        for left, right in [("actual", "exact"), ("pred", "exact"), ("pred", "actual")]:
            pair = left + "_" + right
            stats[pair + "_misses"] = sum(
                (r[left + "_kg"] > 0) != (r[right + "_kg"] > 0) for r in group
            )
            stats[pair + "_l1"] = math.fsum(r[pair + "_l1"] for r in group) / len(group)
        totals.append(stats)
    for fixture in FIXTURES:
        runs = [r for r in totals if r["fixture"] == fixture]
        trials = [v for (f, n, c), v in cases.items() if f == fixture]
        print(
            fixture,
            "false active / inactive",
            *[
                sum(
                    (r["pred_kg"] > 0) == active and (r["actual_kg"] > 0) != active
                    for group in trials
                    for r in group
                )
                for active in [True, False]
            ],
        )
        print(
            "fine early separation",
            sum(
                r["pred_lower_m3"] > r["actual_upper_m3"]
                for group in trials
                for r in group
                if r["n"] == max(GRIDS)
            ),
        )
        print(
            "closer mean L1",
            sum(r["pred_actual_l1"] < r["actual_exact_l1"] for r in runs),
        )
        for suffix in ["_m2_s", "_kg"]:
            print(
                suffix,
                "closer totals",
                sum(
                    abs(r["pred" + suffix] - r["actual" + suffix])
                    < abs(r["exact" + suffix] - r["actual" + suffix])
                    for r in runs
                ),
            )
            pairs = {(r["n"], r["c"]): r for r in runs}
            for field in ["pred" + suffix, "actual" + suffix]:
                print(
                    field,
                    "high C minus low C",
                    [
                        round(
                            pairs[n, CLOCKS[1]][field] - pairs[n, CLOCKS[0]][field], 8
                        )
                        for n in GRIDS
                    ],
                )
    save(out / "sections.csv", sections)
    save(out / "totals.csv", totals)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
    wet(work, out)
    dry(work, out)
