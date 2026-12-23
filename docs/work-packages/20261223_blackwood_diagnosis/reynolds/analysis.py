"""Independent positive-root inventory. Work in q² f, never across the jump."""

import csv
import math
import sys
from pathlib import Path

G = 9.81
NU = 1.14e-6
LIMIT = 1000
QC = LIMIT * NU
RAIN = 3393 * (20 / 3.6e6) ** 0.407
SLOPE = 0.09378848224878311
LAI = 11.874844551086426
HEIGHT = 7.789194583892822
EPS = sys.float_info.epsilon


def resistance(h, cover, lai, height, term):
    """Papanicolaou (2018), equations 2–7. All study depths are below D_r."""
    assert 0 < h < 0.06
    form = (16 / math.pi) * (h / 0.06) * cover
    veg = 0
    if lai > 0 and height > 0:
        length = height / lai
        beta = min(0.135 * math.sqrt(lai / height), 0.33)
        b = 1 / (2 * beta**2 * length)
        veg = math.sqrt(
            2 * beta * length / h * math.exp(-height * b) * math.expm1(h * b)
        )

    def total(q, upper):
        re = q / NU
        skin = 3.19 / re**0.45 if upper else (500 + term) / re
        fr = q / math.sqrt(G * h**3)
        wave = 3.32 * cover * (1 / math.sqrt(fr) if fr > 0.5 else fr / 0.5**1.5)
        return skin + form + wave + veg

    return total


def bracket(fn, left, right):
    assert fn(left) <= 0 <= fn(right)
    while math.nextafter(left, right) != right:
        mid = (left + right) / 2
        if fn(mid) > 0:
            right = mid
        else:
            left = mid
    return left, right


def inventory(h, slope=SLOPE, cover=0.1, lai=LAI, height=HEIGHT, term=RAIN):
    f = resistance(h, cover, lai, height, term)
    k = 8 * G * slope * h**3
    roots = {}
    if k <= QC**2 * f(QC, False):
        roots["low"] = bracket(lambda q: q * q * f(q, False) - k if q else -k, 0.0, QC)
    if k > QC**2 * f(QC, True):
        # Skin alone gives an upper bound. Double the bracket if rounded down.
        end = (k / (3.19 * NU**0.45)) ** (1 / 1.55)
        while end**2 * f(end, True) < k:
            end *= 2
        roots["high"] = bracket(lambda q: q * q * f(q, True) - k, QC, end)
    return roots


def check(work):
    # Independently bisect the two one-sided threshold depths.
    bounds = {}
    for branch, upper in [("high", True), ("low", False)]:

        def boundary(h, upper=upper):
            return 8 * G * SLOPE * h**3 - QC**2 * resistance(h, 0.1, LAI, HEIGHT, RAIN)(
                QC, upper
            )

        bounds[branch] = bracket(boundary, 0.004, 0.006)
    with (work / "bounds.csv").open("w") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["boundary", "lower_m", "upper_m", "other_branch_q_m2_s"])
        for name, (lo, hi) in bounds.items():
            other = inventory(lo)["low"] if name == "high" else inventory(hi)["high"]
            writer.writerow([name, lo, hi, other[0]])
    cases = {
        1: (0.005, SLOPE, RAIN),
        195: (1.0760235743053417e-7, 0.3260345757007599, 26.768220192658323),
    }
    for row in csv.DictReader((work / "threshold.csv").open()):
        h, s, t = cases[int(row["hill"])]
        q = float(row["q_input_m2_s"])
        upper = row["position"] == "above"
        re = float(row["re"])
        assert (re > LIMIT) == upper and (re == LIMIT) == (row["position"] == "at")
        skin = 3.19 / re**0.45 if upper else (500 + t) / re
        f = resistance(h, 0.1, LAI, HEIGHT, t)(q, upper)
        for col, expected in [
            ("skin", skin),
            ("total", f),
            ("q_model_m2_s", math.sqrt(8 * G * s * h**3 / f)),
        ]:
            assert math.isclose(float(row[col]), expected, rel_tol=16 * EPS)
    seeds = list(csv.DictReader((work / "seeds.csv").open()))
    with (work / "roots.csv").open("w") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "hill",
                "branch",
                "q_lo_m2_s",
                "q_hi_m2_s",
                "re",
                "f",
                "dq_dh_m_s",
                "frozen_m_s",
                "native_c_m_s",
            ]
        )
        for hill, (h, s, t) in cases.items():

            def roots(depth, s=s, t=t):
                return inventory(depth, s, term=t)

            valid = roots(h)
            assert set(valid) == ({"low", "high"} if hill == 1 else {"low"})
            for name, (lo, hi) in valid.items():
                # Centered difference with relative step eps^(1/3), balancing
                # truncation and cancellation in the independently solved q(h).
                dh = h * EPS ** (1 / 3)
                derivative = (roots(h + dh)[name][0] - roots(h - dh)[name][0]) / (
                    2 * dh
                )
                frozen = 1.5 * lo / h
                f = resistance(h, 0.1, LAI, HEIGHT, t)(lo, name == "high")
                speeds = []
                for row in seeds:
                    if int(row["hill"]) != hill:
                        continue
                    accepted = row["accepted"] == "true"
                    assert accepted == (hill == 1 or row["start"] == "cold")
                    if not accepted:
                        assert float(row["abs_residual_m2_s"]) > 1e-18
                        if row["start"] == "prior":
                            seed = float(row["seed_m2_s"])
                            assert seed * math.exp(-2 * 8) > hi
                            assert math.isclose(
                                float(row["q_est_m2_s"]),
                                seed * math.exp(-2 * 8),
                                rel_tol=16 * EPS,
                            )
                        continue
                    selected = "high" if row["start"] == "product" else "low"
                    if selected != name:
                        continue
                    assert math.isclose(float(row["q_model_m2_s"]), lo, rel_tol=1e-12)
                    speed = float(row["celerity_m_s"])
                    assert math.isclose(
                        speed, max(frozen, derivative), rel_tol=16 * EPS ** (2 / 3)
                    )
                    speeds.append(speed)
                writer.writerow(
                    [hill, name, lo, hi, lo / NU, f, derivative, frozen, speeds[0]]
                )
    sweep = list(csv.DictReader((work / "sweep.csv").open()))
    assert len(sweep) == 201
    for row in sweep:
        h = float(row["depth_mm"]) / 1000
        solutions = inventory(h)
        assert (len(solutions) == 2) == (bounds["high"][1] < h < bounds["low"][0])
        for direction, root in zip(
            ["rising_q", "falling_q"],
            [min(solutions.values()), max(solutions.values())],
        ):
            # The source tolerance applies to a fixed point residual. Its
            # local logarithmic derivative is >= 1/2 on either smooth branch.
            assert math.isclose(float(row[direction]), root[0], rel_tol=2e-12)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
