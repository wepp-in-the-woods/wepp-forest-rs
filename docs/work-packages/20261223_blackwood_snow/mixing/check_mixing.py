"""Independent scalar, volume-based replay of every linked storm and dry interval."""

import sys
from math import exp, log
from pathlib import Path

import numpy as np
import pandas as pd
from mixing import MAIN, SITES, ledger


def compress(volume, mass, above, c):
    if not mass:
        assert volume == 0
        return 0.0
    initial = exp(0.023 * mass / volume)
    stress = 9.80665 * (above + mass / 2)
    final = initial + 3600 * 0.023 * 250 * stress * exp(0.1 * c) / 7622370
    return 0.023 * mass / log(final)


def replay(hours, temp, event):
    row = event.iloc[0]
    old = mass = row.s0
    one = lower = row.d0
    upper = new = 0.0
    for x in event.itertuples():
        a = hours[int(x.pos)]
        assert a[0, 0] == 1000 * x.date.year + x.date.day_of_year
        snow = a[:, 2] - a[:, 3]
        if x.dry:
            assert not snow.any() and x.gauge == 0
        else:
            assert x.ds > 0 and x.gauge > 0 and snow.sum() > 0
        for hour, c in enumerate(temp[int(x.pos), :, 1]):
            one = compress(one, mass, 0, c)
            upper = compress(upper, new, 0, c)
            lower = compress(lower, old, new, c)
            # Independent total-column weight and volume accounting.
            stress = old * (old / 2 + new) + new * new / 2
            np.testing.assert_allclose(stress, mass**2 / 2, rtol=1e-12)
            if x.dry:
                change = x.ds / 24
                ratio = (mass + change) / mass
                one *= ratio
                upper *= ratio
                lower *= ratio
                old *= ratio
                new *= ratio
            else:
                change = x.ds * snow[hour] / snow.sum()
                one += change / 100
                upper += change / 100
                new += change
            mass += change
        yield [mass - x.s1, old + new - x.s1, one - x.bulk, lower + upper - x.layer]


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:])
    df = pd.read_parquet(out / "pairs.parquet")
    daily = df[(df["mode"] == "D") & (df.case == MAIN) & (df.shift_days == 0)]
    np.testing.assert_allclose(
        daily.raw, daily["add"] - daily.settle - daily.loss, atol=1e-13, rtol=0
    )
    dry = daily[daily.dry]
    np.testing.assert_allclose(dry.split, dry.one)
    assert (dry.one <= dry.fixed + 1e-13).all()
    results = []
    for site in SITES.index:
        folder = work / "creep" / str(site) / ("D-" + MAIN) / "zero-audit"
        hours = ledger(folder, "hours", 16, {})
        temp = ledger(folder, "temperature", 5, {})
        for _, event in daily[daily.site == site].groupby("event"):
            results.extend(replay(hours, temp, event))
    errors = np.abs(results).max(axis=0)
    print("Linked days", len(results), "max SWE errors (mm), depth errors (m)", errors)
    # Roundoff at the scale of each stock over the longest linked sequence.
    limit = 24 * daily.groupby(["site", "event"]).size().max() * np.finfo(float).eps
    assert (errors[:2] < limit * daily.s1.max()).all()
    assert (errors[2:] < limit * daily.d1.max()).all()
