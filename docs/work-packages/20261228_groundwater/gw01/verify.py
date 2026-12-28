"""Independent annual HBP and network closure and event ranking against GW0."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from check import SHARES, table


def main(x, dest):
    windows = pd.read_csv(dest / "events.csv")
    quality = []
    for key, w in windows.groupby("case", sort=False):
        base = w[w["mode"] == "local"].set_index("event")
        for m in SHARES:
            a = w[w["mode"] == m].set_index("event")
            assert len(a) == 36
            ranks = a["rank"] - base["rank"]
            crossings = a.signed_t * base.signed_t < 0
            qualified = a.ratio.between(0.5, 1.5)
            quality.append(
                {
                    "case": key,
                    "mode": m,
                    "hits": qualified.sum(),
                    "band_change": (qualified != base.ratio.between(0.5, 1.5)).sum(),
                    "sign_change": crossings.sum(),
                    "rank_change": (ranks != 0).sum(),
                    "max_places": ranks.abs().max(),
                    "highest_event": a.export_t.idxmax(),
                    "rank_corr": a["rank"].corr(a.obs_rank),
                    "largest_event_change_t": (a.export_t - base.export_t).abs().max(),
                    "event_id": (a.export_t - base.export_t).abs().idxmax(),
                }
            )
    pd.DataFrame(quality).to_csv(dest / "rank.csv", index=False, float_format="%.12g")
    audited = []
    for key in ["D10", "D25", "Rule", "Map"]:
        ref = x / f"full-{key}-local"
        cols = ["Runoff Volume", "Subrunoff Volume", "Baseflow Volume"]
        hills = (
            pd.read_parquet(
                table(ref, "loss_pw0.all_years.hill"), columns=["year", *cols]
            )
            .groupby("year")[cols]
            .sum()
        )
        for m in SHARES:
            case = x / f"full-{key}-{m}"
            f = pd.read_parquet(case / "checked.parquet")
            g = f.groupby("year").sum()
            np.testing.assert_array_equal(hills.index, g.index)
            for yr in g.index:
                sources = hills.loc[yr]
                rec = g.loc[yr]
                admitted = rec.gain_m3 + rec.base_m3
                total = sources.sum() + rec.local_m3
                err = total - rec.loss_m3 - rec.gauge_m3 - rec.change_m3
                audited.append(
                    {
                        "case": key,
                        "mode": m,
                        "year": yr,
                        "surface_m3": sources.iloc[0],
                        "subsurface_m3": sources.iloc[1],
                        "groundwater_m3": sources.iloc[2],
                        "admission_gap_m3": admitted - sources.iloc[2],
                        "channel_supply_m3": rec.local_m3,
                        "loss_m3": rec.loss_m3,
                        "storage_change_m3": rec.change_m3,
                        "route_m3": rec.volume_m3,
                        "gain_m3": rec.gain_m3,
                        "gauge_m3": rec.gauge_m3,
                        "residual_m3": err,
                        "residual_ppm": err * 1e6 / total,
                    }
                )
            if key in ("D10", "Rule"):
                pilot = pd.read_parquet(x / f"pilot-{key}-{m}/checked.parquet")
                np.testing.assert_array_equal(f.loc[pilot.index], pilot)
    water = pd.DataFrame(audited)
    assert np.isfinite(water.select_dtypes("number")).all().all()
    print(water[["admission_gap_m3", "residual_m3", "residual_ppm"]].abs().max())
    water.to_csv(dest / "water.csv", index=False, float_format="%.15g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
