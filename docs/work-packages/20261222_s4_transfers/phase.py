"""Verify every controlled shift, including all six changes of duration."""

import sys
from collections import defaultdict
from math import fsum
from pathlib import Path

import numpy as np
from trial import S3, base

# isort: split
from compare import gamma, write

CLEAN = str.maketrans("[],", "   ")


def phase(root):
    cases = defaultdict(dict)
    seen = set()
    active = False
    with (root / "1641/log").open() as log:
        for line in log:
            if line.startswith("SHIFT "):
                _, s, t, m, k, h, a, b = line.split()
                active = True
                s, t, k, h = map(int, (s, t, k, h))
                key = s, t, m, k, h
                assert key not in seen
                seen.add(key)
                for name, d in [("outlet", a), ("span", b)]:
                    cases[s, t, m, name][h] = int(d)
            if line.startswith("DONE"):
                active = False
            if not active:
                continue
            if line.startswith("SUPPLY "):
                f = line.translate(CLEAN).split()
                which = f[1]
                stress = float(f[11])
                early, last = map(float, f[6:8])
                fraction = last / (early + last) if early + last else 0.0
                tags = []
            if line.startswith("TAG "):
                _, kind, o, d, *v = line.translate(CLEAN).split()
                tags.append((kind, int(o), int(d), np.array(v, float)))
            if line.startswith("MASS "):
                f = line.translate(CLEAN).split()
                assert which == f[1]
                rec = cases[s, t, m, which]
                minute = h * 60 + int(f[5]) % 60
                assert int(f[4]) == rec[h] and (k, minute) not in rec
                rec[k, minute] = np.array(f[6:], float), stress, fraction, tags
    assert len(seen) == 3600 and len(cases) == 1200
    trace = base.read(S3 / "pulse.csv")
    target = fsum(float(x["det_kg"]) for x in trace if x["rule"] == "fixed1")
    peak = max(float(x["max_classifier_pa"]) for x in trace if x["rule"] == "fixed1")
    rows = []
    for (s, t, m, name), rec in cases.items():
        if m == "true":
            continue
        other = cases[s, t, "true", name]
        assert rec.keys() == other.keys() and (rec[0], rec[1]) == (other[0], other[1])
        arriving = defaultdict(lambda: np.zeros(5))
        checks = defaultdict(lambda: np.zeros(5))
        joined = []
        values = defaultdict(list)
        for key in rec:
            if isinstance(key, int):
                continue
            k, j = key
            v, stress, fraction, _ = rec[key]
            u, stress2, ratio, tags2 = other[key]
            assert np.array_equal(v, u) and stress == stress2 and fraction == ratio
            dt = rec[j // 60]
            if k == 2:
                values["det"].append(v[0])
                values["peak"].append(stress)
                values["out"].extend(v[8:13])
            if k == 3:
                assert not any(v[8:13])
                values["dep"].append(v[1])
            arriving[k, j] += v[3:8]
            if k < 3:
                arriving[k + 1, j] -= v[8:13] - v[13:]
                arriving[k + 1, j + dt] -= v[13:]
                if j + dt == 60:
                    joined.extend(v[13:])
            # Day tags change across midnight. Sum each class by origin
            # independently of the gross results and verify the actual keys.
            for kind, o, d, x in tags2:
                assert 2686 <= d <= 2686 + j // 60
                if kind == "OUT" and k == 3:
                    raise AssertionError("unexpected export")
                if kind == "IN":
                    assert o < k
                    checks[k, j, o, d] += x
                if o == k:
                    assert d == 2686 + j // 60
                if kind == "OUT":
                    checks[k + 1, j, o, d] -= x * (1 - fraction)
                    checks[k + 1, j + dt, o, d] -= x * fraction
            for kind, idx in [("IN", 3), ("OUT", 8)]:
                got = sum((x for label, _, _, x in tags2 if kind == label), np.zeros(5))
                assert max(abs(got - v[idx : idx + 5])) <= gamma(440, 2**-53) * sum(v)
        err = max(abs(np.array(list(arriving.values()))).flat)
        transferred = fsum(values["out"])
        assert err <= gamma(12, 2**-53) * transferred
        origin_error = max((max(abs(v)) for v in checks.values()), default=0.0)
        assert origin_error <= gamma(12, 2**-53) * transferred
        det = fsum(values["det"])
        assert (
            abs(transferred - fsum(values["dep"])) <= gamma(440, 2**-53) * transferred
        )
        if t == 4 or (t == 0 and name == "span"):
            assert det == target and max(values["peak"]) == peak
        rows.append(
            {
                "shift": s,
                "case": ["adaptive", "1_5", "1_60", "5_60", "minute"][t],
                "lane": name,
                "first_min": rec[0],
                "second_min": rec[1],
                "crossing_kg": fsum(joined),
                "max_link_kg": err,
                "max_source_kg": origin_error,
                "peak_pa": max(values["peak"]),
                "det_kg": det,
                "delivery_kg": transferred,
                "bed_kg": fsum(values["dep"]),
            }
        )
    write(root, "phase", rows)


if __name__ == "__main__":
    phase(Path(sys.argv[1]))
