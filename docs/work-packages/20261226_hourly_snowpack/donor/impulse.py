"""Independent arrival CDF for serial equal linear stores."""

import csv
import sys
from math import comb, fsum
from pathlib import Path

import pandas as pd


def cdf(n, h, r, lag):
    # With delayed handoff the nth discharge requires n successes in h
    # trials. Immediate handoff gives each next stage one extra trial.
    trials = h if lag else h + n - 1
    if trials < n:
        return 0.0
    # Sum the shorter binomial tail for the early, tiny signals.
    if trials < 200:
        return fsum(
            comb(trials, j) * r**j * (1 - r) ** (trials - j)
            for j in range(n, trials + 1)
        )
    return 1 - fsum(comb(trials, j) * r**j * (1 - r) ** (trials - j) for j in range(n))


def run(root, out):
    rows = []
    support = []
    stalls = []
    for f in sorted((root / "pulse").glob("[DS]-*.txt")):
        with f.open() as src:
            for kind, m, arm, n, h, *values in csv.reader(src):
                n, h = int(n), int(h)
                meta = {"mode": m, "arm": arm, "n": n}
                if kind == "stall":
                    stock, threshold, draw, spacing = map(float, values)
                    assert draw < spacing / 2
                    stalls.append(
                        {
                            **meta,
                            "hour": h,
                            "stock_m": stock,
                            "threshold_m": threshold,
                            "draw_m": draw,
                            "spacing_m": spacing,
                        }
                    )
                    continue
                if kind == "support":
                    q, a, b = map(float, values)
                    support.append(
                        {
                            **meta,
                            "offset": h,
                            "lateral_mm": 1000 * q,
                            "upper_mm": 1000 * a,
                            "bottom_mm": 1000 * b,
                        }
                    )
                    continue
                rate, passed, stored, held, median = map(float, values)
                ref = cdf(n, h, rate, arm in ["wait", "both"])
                rows.append(
                    {
                        **meta,
                        "hour": h,
                        "fraction_per_hour": rate,
                        "exit_fraction": passed / 0.08,
                        "analytic": ref,
                        "discrepancy": passed / 0.08 - ref,
                        "stock_m3": stored,
                        "queued_m3": held,
                        "balance_m3": 0.08 - passed - stored - held,
                        "median_hour": int(median) or None,
                    }
                )
    assert len(support) == 96 and len(rows) == 320
    pd.DataFrame(stalls).to_csv(out / "precision.csv", index=False)
    df = pd.DataFrame(rows)
    for name, frame in [("support", pd.DataFrame(support)), ("pulse", df)]:
        frame.to_csv(out / (name + ".csv"), index=False, float_format="%.12g")
    print(
        df.groupby("mode")[["discrepancy", "balance_m3"]].agg(lambda x: x.abs().max())
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
