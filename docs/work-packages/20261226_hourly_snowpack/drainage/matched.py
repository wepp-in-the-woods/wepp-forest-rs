"""Replay one hour at a time on identical entering states and external inputs."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from column import records, step, verify
from histories import ARMS, MAPS

TRIALS = ["control", "local", "open", "joint", "curve", "power"]


def match(job):
    work, b, h, n, arm = job
    key = "D" if arm == "control" else "D-" + arm
    audit = []
    rows = []
    layers = []
    for r in records(work / b / key, b, h, n):
        out = step(r["opening"], r, arm)
        gap = verify(r, out)
        audit.append((b, h, arm, r["year"], gap))
        if arm != "control":
            continue
        xs = {trial: step(r["opening"], r, trial) for trial in TRIALS}
        z = step(r["opening"], r, "control", space=True)
        room = step(r["opening"], r, "joint", space=True)
        summary = {trial: x["draw"].sum() for trial, x in xs.items()}
        summary.update(
            room=room["draw"].sum(),
            first=xs["joint"]["first"].sum(),
            ceiling=r["full"].sum(),
            space=z["draw"].sum(),
            space_close_gap=abs(z["close"] - out["close"]).max(),
            counterflow=np.minimum(out["down"][:-1], out["up"][1:]).sum(),
            space_counterflow=np.minimum(z["down"][:-1], z["up"][1:]).sum(),
        )
        rows.append(
            dict(
                basin=b,
                hill=h,
                ofe=r["ofe"],
                terminal=r["ofe"] == n,
                year=r["year"],
                area=r["area"],
                **{k: v * 1000 for k, v in summary.items()},
            )
        )
        if h == 1:
            for i, depth in enumerate(r["dz"].cumsum()):
                u = out["up"][i + 1] if i + 1 < len(r["dz"]) else 0.0
                layers.append(
                    dict(
                        basin=b,
                        ofe=r["ofe"],
                        year=r["year"],
                        bottom=round(depth * 1000),
                        down=out["down"][i] * 1000,
                        back=u * 1000,
                        net=(out["down"][i] - u) * 1000,
                        incoming=r["input"][i] * 1000,
                        stock=(out["close"][i] - r["opening"][i]) * 1000,
                        first=xs["joint"]["first"][i] * 1000,
                        room=room["draw"][i] * 1000,
                        **{trial: x["draw"][i] * 1000 for trial, x in xs.items()},
                    )
                )
    return audit, rows, layers


def main(work, out, arms):
    jobs = [
        (work, b, h, len(g), arm)
        for (b, h), g in MAPS.groupby(["basin", "hill"])
        for arm in arms
    ]
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(match, jobs))
    errs = pd.DataFrame(
        [v for e, _, _ in results for v in e],
        columns=["basin", "hill", "arm", "year", "gap_mm"],
    )
    print(errs.groupby("arm").gap_mm.agg(["size", "max"]))
    assert errs.gap_mm.max() < 1e-5
    errs.groupby(["basin", "arm", "year"]).gap_mm.agg(["size", "max"]).to_csv(
        out / "reconstruction.csv", float_format="%.10g"
    )
    data = pd.DataFrame([v for _, d, _ in results for v in d])
    layers = pd.DataFrame([v for _, _, e in results for v in e])
    layers.groupby(["basin", "year", "ofe", "bottom"]).sum().to_csv(
        out / "faces.csv", float_format="%.10g"
    )
    panel = []
    for (b, y), g in data.groupby(["basin", "year"]):
        scale = MAPS.loc[MAPS.basin == b, "area"].sum()
        assert abs(g.drop_duplicates(["hill", "ofe"]).area.sum() / scale - 1) < 1e-7
        for scope, df in [("all", g), ("terminal", g[g.terminal])]:
            cols = TRIALS + [
                "room",
                "first",
                "ceiling",
                "space",
                "counterflow",
                "space_counterflow",
            ]
            weighted = df[cols].mul(df.area / scale, axis=0).sum()
            panel.append(
                dict(
                    basin=b,
                    year=y,
                    scope=scope,
                    **weighted.to_dict(),
                    max_space_gap=df.space_close_gap.max(),
                )
            )
    pd.DataFrame(panel).to_csv(out / "matched.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(
        *map(Path, sys.argv[1:3]),
        ["control"] if "--reference" in sys.argv else ["control", *ARMS],
    )
