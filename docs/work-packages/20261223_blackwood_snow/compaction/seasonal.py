"""Compare depth and apparent density on common observation dates."""

import sys
from pathlib import Path

import pandas as pd
from evaluate import ALL, ARMS, HERE, KEYS, SITES


def summaries(work):
    for site in SITES.index:
        for case in KEYS:
            f = pd.read_parquet(work / f"{site}-{case}.parquet")
            o = f.obs
            for arm in ARMS:
                cases = {law: f[arm + "_" + law] for law in ALL}
                shared = (o.s > 0) & (o.d > 0)
                for x in cases.values():
                    shared &= (x.s > 0) & (x.d > 0)
                for mo in range(13):
                    sample = (o.index.month == mo) if mo else o.d.notna()
                    keep = sample & shared
                    for law, x in cases.items():
                        diff = x.d[sample] - o.d[sample]
                        density = x.s[keep] / x.d[keep]
                        obs = o.s[keep] / o.d[keep]
                        yield {
                            "site": site,
                            "case": case,
                            "arm": arm,
                            "month": mo,
                            "law": law,
                            "depth_days": diff.count(),
                            "bias_m": diff.mean(),
                            "mae_m": diff.abs().mean(),
                            "shared_snow_days": keep.sum(),
                            "obs_median": obs.median(),
                            "sim_median": density.median(),
                            "median_delta": (density - obs).median(),
                        }


if __name__ == "__main__":
    pd.DataFrame(summaries(Path(sys.argv[1]))).to_csv(
        HERE / "seasonal.csv", index=False, float_format="%.8g"
    )
