"""Additional checks and compact hourly and spatial slices used by the report."""

import numpy as np
import pandas as pd
from results import save


def selected(w):
    dates = {
        "cedar": ["1994-10-26", "1994-10-27", "1999-11-25", "1999-02-24", "1997-03-02"],
        "blackwood": [
            "1990-04-13",
            "1990-04-14",
            "1996-12-16",
            "1996-12-29",
            "1997-01-01",
        ],
    }
    rows = []
    hours = []
    checks = pd.read_csv(w / "closure.csv")
    for r in checks.itertuples():
        b, h = r.basin, r.hill
        base = w / r.grid / b / str(h) / "D" / r.arm
        df = pd.read_parquet(base / "layers.parquet")
        y = pd.read_parquet(base / "daily.parquet")
        total = df.drop_duplicates("cell").area.sum()
        for day, src in df.groupby("date"):
            # Independent daily outlet and basal checks against the public pass and WAT.
            lat = (
                src.loc[src.cell == r.columns, "lateral"].sum()
                * src.area.iloc[-1]
                / total
            )
            basal = (src.basal * src.area).sum() / total
            np.testing.assert_allclose(
                [lat, basal],
                y.loc[day, ["lateral", "basal"]],
                rtol=8 * np.finfo("f").eps,
                atol=24e-6 / total,
            )
            if day not in dates[b]:
                continue
            meta = {"grid": r.grid, "basin": b, "hill": h, "arm": r.arm, "date": day}
            # Save a per-column view at native depths and a time series for each contact.
            group = src.groupby(["cell", "top", "bottom"])
            sums = [
                "intake",
                "received",
                "request",
                "lateral",
                "down",
                "up",
                "basal",
                "returned",
                "root",
                "soil_evap",
            ]
            local = group[sums].sum()
            local["opening"] = group.opening.first()
            local["closing"] = group.closing.last()
            local["switches"] = group.trigger.apply(lambda v: v.between(1, 3).sum())
            local["area"] = group.area.first()
            rows.append(local.reset_index().assign(**meta))
            t = src.copy()
            t["switch"] = t.trigger.between(1, 3).astype(int)
            t["toe"] = t.lateral.where(t.cell == r.columns, 0)
            fields = sums + ["closing", "opening", "switch", "toe"]
            t[fields] = t[fields].mul(t.area / total, axis=0)
            hourly = t.groupby(["hour", "top", "bottom"])[fields].sum().reset_index()
            hours.append(hourly.assign(**meta))
    save(pd.concat(rows, ignore_index=True), w / "selected.csv")
    save(pd.concat(hours, ignore_index=True), w / "timeline.csv")
