"""Inspect differences in daily winter release despite unchanged weather input."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reduce import cal, raw, weeks
from run import put


def check(w, out):
    cases = pd.read_csv(w / "results/cases.csv")
    saved = []
    extremes = []
    for i, group in cases.groupby("hill"):
        for case in group.itertuples():
            arm = case.arm
            p = w / arm / str(i)
            if (p / "reuse").exists():
                continue
            v, t = raw(p, case.ofes)
            if arm == "B":
                ref = v
                base = t
                continue
            diff = (v["liquid"] - ref["liquid"]) * 1000
            for k, j in zip(*np.nonzero(diff)):
                r = {
                    "hill": i,
                    "ofe": j + 1,
                    "arm": arm,
                    "date": cal[k].date(),
                    "autumn": k in weeks,
                    "delta_mm": diff[k, j],
                }
                for key in ("liquid", "snow", "ice", "thaw"):
                    for label, x in [("B", ref), ("case", v)]:
                        r[key + "_" + label] = 1000 * x[key][k, j]
                saved.append(r)
            for key in ("surface", "lateral", "recharge", "sediment"):
                a, b = t[key], base[key]
                k = abs(a - b).argmax()
                extremes.append(
                    {
                        "hill": i,
                        "arm": arm,
                        "flux": key,
                        "date": cal[k].date(),
                        "B": b[k],
                        "candidate": a[k],
                        "delta": a[k] - b[k],
                        "total_B": b.sum(),
                        "total_candidate": a.sum(),
                    }
                )
    put(pd.DataFrame(saved), out / "release.csv")
    put(pd.DataFrame(extremes), out / "extremes.csv")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
