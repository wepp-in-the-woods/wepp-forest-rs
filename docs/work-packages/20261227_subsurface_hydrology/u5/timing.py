"""Check whether a changed hour of maximum means the hydrograph moved."""

import math
import sys
from pathlib import Path

import pandas as pd
from runs import location
from verify_live import hourly


def compare(root):
    folder = root / "tables"
    rows = pd.read_csv(folder / "shifts.csv")
    sizes = pd.read_csv(folder / "resources.csv").set_index(
        ["path", "basin", "hill", "run"]
    )
    out = []
    for (tag, b, h), cases in rows.groupby(["path", "basin", "hill"]):
        assert tag == "shipped"
        hydro = {}
        for arm in ["original", "fixed"]:
            area = sizes.at[(tag, b, h, arm), "area_m2"]
            hydro[arm] = hourly(location(root, arm, b, h), h, area)
        for day, group in cases.groupby("date"):
            metric = {}
            for r in group.itertuples():
                bins = hydro[r.run].loc[day]
                peak = int(bins.idxmax())
                assert peak == (r.old_hour if r.run == "original" else r.new_hour)
                gap = abs(bins.loc[r.old_hour] - bins.loc[r.new_hour])
                center = math.fsum((i - 0.5) * q for i, q in bins.items()) / math.fsum(
                    bins
                )
                metric[r.run] = (peak, gap, center)
            first, second = metric["original"], metric["fixed"]
            out.append(
                {
                    "basin": b,
                    "hill": h,
                    "date": day,
                    "peak_move_h": second[0] - first[0],
                    "original_gap_mm": first[1],
                    "fixed_gap_mm": second[1],
                    "original_center_h": first[2],
                    "fixed_center_h": second[2],
                    "center_move_s": (second[2] - first[2]) * 3600,
                }
            )
    pd.DataFrame(out).to_csv(folder / "timing.csv", index=False, float_format="%.15g")


if __name__ == "__main__":
    compare(Path(sys.argv[1]).resolve())
