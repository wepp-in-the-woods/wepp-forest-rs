"""Recover net fluxes through the upper and lower faces of the Cedar deep interval."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def ledger(work, arm):
    daily = pd.read_parquet(work / f"cedar/D-{arm}/1.parquet")
    records = {}
    with (work / f"summer/{arm}/err").open() as file:
        for line in file:
            if not line.startswith(("W,1994,", "P,1994,", "F,1994,")):
                continue
            kind, _, j, i, h, *values = line.split(",")
            assert i == "1"
            records.setdefault((int(j), int(h)), {})[kind] = np.array(values, float)
    assert len(records) == 153 * 24
    rows = []
    for (j, h), rec in sorted(records.items()):
        _, supply, incoming = rec["W"][:3]
        assert incoming == 0
        opening, ice, *_ = rec["W"][3:].reshape(-1, 5).T
        post = rec["P"][1:]
        close, draw = rec["F"][2:].reshape(-1, 2).T
        # Only the top two layers get external input. Evaporation is above both faces.
        down = supply + np.cumsum(opening - post)
        assert abs(down[-1] - rec["P"][0]) < 1e-12
        up = np.cumsum((post - close - draw)[::-1])[::-1]
        assert min(up[4], up[8]) > -1e-12
        rows.append(
            [
                j,
                h,
                down[3],
                up[4],
                down[7],
                up[8],
                draw[4:8].sum(),
                (opening + ice)[4:8].sum(),
            ]
        )
    x = pd.DataFrame(
        rows,
        columns=[
            "j",
            "h",
            "down600",
            "up600",
            "down1400",
            "up1400",
            "lateral",
            "start",
        ],
    )
    start = x.groupby("j").start.first() * 1000
    x = (
        x.groupby("j")[["down600", "up600", "down1400", "up1400", "lateral"]].sum()
        * 1000
    )
    x.index = pd.to_datetime("1994" + x.index.astype(str), format="%Y%j")
    x["opening"] = daily.deep.shift().loc[x.index]
    x["change_before_hour1"] = start.to_numpy() - x.opening
    x["closing"] = daily.deep.loc[x.index]
    x["net600"] = x.down600 - x.up600
    x["net1400"] = x.down1400 - x.up1400
    x["uptake"] = daily.deep_uptake.loc[x.index]
    x["target"] = daily.deep_target.loc[x.index]
    x["total_uptake"] = daily.uptake.loc[x.index]
    x["residual"] = (
        x.opening
        + x.change_before_hour1
        + x.net600
        - x.net1400
        - x.lateral
        - x.uptake
        - x.closing
    )
    assert x.residual.abs().max() < 1e-8, x.residual.abs().nlargest()
    return x


if __name__ == "__main__":
    work, out = map(Path, sys.argv[1:])
    y = pd.concat(
        [ledger(work, arm) for arm in ("prepared", "source")],
        keys=["prepared", "source"],
        names=["arm", "date"],
    )
    y.to_csv(out / "summer.csv", float_format="%.11g")
    print(
        y.loc[(slice(None), slice("1994-07-01", "1994-09-30")), :]
        .groupby(level=0)
        .sum()
        .T
    )
