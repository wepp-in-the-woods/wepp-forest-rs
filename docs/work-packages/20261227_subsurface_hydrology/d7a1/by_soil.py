"""Locate changes in annual recharge using the original restriction classes."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from groundwater import ANCHOR, AREA, CAL, HERE, HILLS, SURVEY, case_path, save, table


def summarize(src, work):
    first = case_path(src, "D25")
    mask = (CAL.year >= 1989) & (CAL.year <= 2005)
    records = []
    for i in HILLS:
        footers = re.findall(
            r"^1 10000\.0 ([\d.]+)$",
            (first / f"runs/p{i}.sol").read_text(),
            re.MULTILINE,
        )
        for key, home in [
            ("D25", first),
            ("B040", work / ANCHOR),
            ("Survey", work / SURVEY),
        ]:
            t = table(
                home / f"hills/{i}/interchange/H.wat.parquet",
                ["OFE", "Area", "Dp", "Ep", "Es", "Er"],
                CAL,
            )
            assert (t["OFE"] == np.arange(1, len(footers) + 1)).all()
            et = t["Ep"] + t["Es"] + t["Er"]
            for j, k in enumerate(footers):
                a = t["Area"][0, j]
                records.append(
                    [
                        key,
                        float(k),
                        a,
                        a * t["Dp"][mask, j].sum() / 17,
                        a * et[mask, j].sum() / 17,
                    ]
                )
    x = pd.DataFrame(records, columns=["case", "archived_k", "area_m2", "deep", "et"])
    assert len(x) == 3 * 2335
    g = x.groupby(["case", "archived_k"]).sum()
    np.testing.assert_allclose(g.area_m2.groupby("case").sum(), AREA)
    for key in ("deep", "et"):
        g[key + "_basin_mm"] = g[key] / AREA
        g[key + "_local_mm"] = g.pop(key) / g.area_m2
    assert g.loc[("D25", 0.0), "deep_basin_mm"] == 0
    save("by_soil", g.reset_index(), HERE)
    print(g.to_string())


if __name__ == "__main__":
    summarize(*[Path(p).resolve() for p in sys.argv[1:]])
