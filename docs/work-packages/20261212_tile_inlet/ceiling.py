"""Bound B2 matrix drainage over all wet-layer combinations at peak conductivities."""
import csv
from itertools import product
from math import fsum, isclose, log
from pathlib import Path
import subprocess
import sys


def peak_layers(work, mode, head, spacing):
    # Check the geometry and take a componentwise upper envelope of SSC.
    hours = 24 if mode == "daily" else 1
    with (work / (mode + ".in")).open() as stream:
        layers = None
        for line in stream:
            values = list(map(float, line.split()))
            assert len(values) == 61
            assert values[:5] == [hours, head, .02, .1, spacing]
            profile = [values[i:i+7] for i in range(5, 61, 7)]
            if layers is None:
                layers = profile
            for ref, current in zip(layers, profile, strict=True):
                assert ref[:2] == current[:2] and ref[4:6] == current[4:6]
                assert current[6] >= 0
                ref[6] = max(ref[6], current[6])
    assert len(layers) == 8 and layers[5][0] == 1.
    return layers


def full_rate(k_mm_h, head, spacing):
    """Full saturation in the 1.4 m B2 column, shallow equivalent-depth branch."""
    d, radius = 1.4 - head, .05
    assert 0 < d/spacing <= .3 and 0 < head
    equivalent = d/(1 + d/spacing*(8/3.14*log(d/radius)-3.4))
    return 24 * k_mm_h * (8*equivalent*head + 4*head**2)/spacing**2


def bound(work, mode, head=1., spacing=10., reference=None):
    layers = peak_layers(work, mode, head, spacing)
    hours = 24 if mode == "daily" else 1
    # Artificially remove donor limitations. With zero ice, 0 is dry and
    # 1 m liquid in any wet layer exceeds FC and the entire 20 mm allowance.
    # These stocks bound rates only. They are never used in a field replay.
    cases = []
    for capacity in (.02, .2):
        for wet in product((0, 1), repeat=8):
            row = [hours, head, capacity, .1, spacing]
            for (base, dz, _, _, fc, coca, k), stock in zip(layers, wet, strict=True):
                assert 0 < fc + (1-coca)*dz < 1-capacity
                row.extend([base, dz, stock, 0, fc, coca, k])
            cases.append(" ".join(map(str, row)))
    result = subprocess.run([reference or work / "reference"], input="\n".join(cases)+"\n",
                            text=True, stdout=subprocess.PIPE, check=True)
    rates = [float(line.split()[0])*1000*(24/hours) for line in result.stdout.splitlines()]
    assert rates[:256] == rates[256:]
    rates = rates[:256]
    assert len(rates) == 256 and min(rates) >= 0 and max(rates) == rates[-1]
    # Independent SI check at the maximizing (fully wet) profile.
    k = fsum(l[1]*l[6] for l in layers) / fsum(l[1] for l in layers)
    si_mm_day = full_rate(k * 3.6e6, head, spacing)
    assert isclose(si_mm_day, max(rates), abs_tol=0.00001)
    print(mode, "SI and native maximum mm/day", si_mm_day, max(rates))
    return max(rates)


def activation(work, mode, targets):
    # In this eight-layer profile the 1 m pipe sits exactly between
    # layers 6 and 7. Test both margins at the same step, including ice.
    wet, flowed = set(), set()
    with (work / (mode + ".csv")).open() as stream:
        for row in csv.DictReader(stream):
            if min(float(row["excess_6_mm"]), float(row["excess_7_mm"])) >= 0:
                wet.add(row["date"])
            if float(row["tile_mm"]) > 0:
                flowed.add(row["date"])
    for group in ("open", "closed", "change", "all"):
        missed = [r for r in targets if group in ("all", r["inferred_drain_state"])
                  and float(r["tile_mm"]) > 0 and r["date"] not in flowed]
        assert all(r["date"] not in wet for r in missed)
        print(mode, group, "observed flow with dry pipe, days and mm",
              len(missed), fsum(float(r["tile_mm"]) for r in missed))


def main():
    forest, work = map(Path, sys.argv[1:])
    region = forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
    with (region / "daily-targets.csv").open() as stream:
        targets = list(csv.DictReader(stream))
    for mode in ("daily", "hourly"):
        activation(work, mode, targets)
    daily, hourly = bound(work, "daily"), bound(work, "hourly")
    assert isclose(daily, hourly, abs_tol=1e-5)
    limit = max(daily, hourly)
    for group in ("open", "closed", "change", "all"):
        high = [(r["date"], float(r["tile_mm"])) for r in targets
                if group in ("all", r["inferred_drain_state"]) and float(r["tile_mm"]) > limit]
        print(group, "days over ceiling, observed mm, excess mm, days above twice ceiling",
              len(high), fsum(q for _, q in high), fsum(q-limit for _, q in high),
              sum(q > 2*limit for _, q in high))


if __name__ == "__main__":
    main()
