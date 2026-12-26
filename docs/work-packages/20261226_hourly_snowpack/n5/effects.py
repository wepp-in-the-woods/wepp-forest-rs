"""Record survey-to-survey storage, all-history seasonal delivery, and hydrograph errors."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from score import HERE, cases, dates, masks, write


def process(work):
    seasonal = []
    differences = []
    transitions = []
    seasons = []
    manifests = []
    for basin in ["blackwood", "cedar"]:
        for mode in "DS":
            for case in cases:
                key = mode + "-" + case
                folder = work / basin / key
                m = {"basin": basin, "model": key}
                a = pd.read_csv(folder / "audit.csv")
                manifests.append(a.assign(**m))
                x = pd.read_parquet(folder / "all.parquet")
                scale = 86400 * 1000 / a.area.sum()
                obs = pd.read_csv(
                    HERE / f"{basin}.csv", parse_dates=["date"], index_col="date"
                ).obs
                x["observed"] = obs * scale
                x["export"] = x.q * scale
                x["soil_change"] = x.soil.diff()
                x["swe_change"] = x.swe.diff()
                keys = [
                    "observed",
                    "export",
                    "precip",
                    "snow",
                    "liquid",
                    "swe_change",
                    "soil_change",
                    "et",
                    "deep",
                    "base",
                    "lateral",
                    "surface",
                    "exchange",
                ]
                for mask in masks.query(
                    "basin==@basin and selection=='all'"
                ).itertuples():
                    y = x.loc[dates(mask)]
                    for first, last in [(11, 12), (1, 3), (4, 7), (8, 10)]:
                        z = y[(y.index.month >= first) & (y.index.month <= last)]
                        # Count represented years. Flag partial quarters in Cedar.
                        n = z.index.year.nunique()
                        seasonal.append(
                            {
                                **m,
                                "period": mask.period,
                                "months": f"{first}-{last}",
                                "n": n,
                                "days": len(z),
                                **(z[keys].sum() / n).to_dict(),
                            }
                        )
                if case == "legacy":
                    reference = x
                for field in [
                    "q",
                    "precip",
                    "snow",
                    "swe",
                    "depth",
                    "ice",
                    "liquid",
                    "soil",
                    "base",
                    "surface",
                    "lateral",
                ]:
                    d = x[field] - reference[field]
                    i = d.abs().idxmax()
                    differences.append(
                        {
                            **m,
                            "field": field,
                            "date": i.date(),
                            "legacy": reference.loc[i, field],
                            "trial": x.loc[i, field],
                            "largest_signed": d.loc[i],
                            "sum_delta": d.sum(),
                            "mean_delta": d.mean(),
                        }
                    )
                for month, v in x.groupby(x.index.month):
                    n = v.index.year.nunique()
                    seasons.append(
                        {
                            **m,
                            "month": month,
                            **{
                                k: v[k].sum() / n
                                for k in [
                                    "precip",
                                    "omitted",
                                    "snow",
                                    "liquid",
                                    "surface",
                                    "lateral",
                                    "base",
                                    "deep",
                                    "et",
                                    "delivery",
                                    "exchange",
                                ]
                            },
                            **{
                                k: v[k].mean()
                                for k in [
                                    "swe",
                                    "cover",
                                    "soil",
                                    "ice",
                                    "gw",
                                    "reach",
                                    "q",
                                ]
                            },
                        }
                    )
                if basin != "blackwood":
                    continue
                for start, end in [
                    ("2021-10-01", "2022-03-11"),
                    ("2022-03-12", "2022-04-09"),
                    ("2022-04-10", "2022-05-14"),
                    ("2021-10-01", "2022-04-09"),
                    ("2021-10-01", "2022-05-14"),
                ]:
                    z = x.loc[start:end]
                    before = x.loc[pd.Timestamp(start) - pd.Timedelta(days=1)]
                    opening = before.swe
                    closing = z.swe.iloc[-1]
                    transitions.append(
                        {
                            "model": key,
                            "start": start,
                            "end": end,
                            "open_swe": opening,
                            "precip": z.precip.sum(),
                            "snow": z.snow.sum(),
                            "rain": z.precip.sum() - z.omitted.sum() - z.snow.sum(),
                            "omitted": z.omitted.sum(),
                            "liquid": z.liquid.sum(),
                            "close_swe": closing,
                            "net_pack_loss": opening + z.snow.sum() - closing,
                            "snow_gap": z.snow_gap.sum(),
                            "soil_change": z.soil.iloc[-1] - before.soil,
                            "et": z.et.sum(),
                            "deep": z.deep.sum(),
                            "base": z.base.sum(),
                            "surface": z.surface.sum(),
                            "lateral": z.lateral.sum(),
                            "outlet_m3": z.q.sum() * 86400,
                        }
                    )
    write("seasonal_water", seasonal)
    write("differences", differences)
    write("retention", transitions)
    write("pathways", seasons)
    pd.concat(manifests, ignore_index=True).to_csv(
        HERE / "passes.csv", index=False, float_format="%.12g"
    )
    s = pd.read_csv(HERE / "storms.csv")
    peaks = []
    for (model, evt), v in s.groupby(["model", "event"]):
        assert len(v) == 96
        peaks.append(
            {
                "model": model,
                "event": evt,
                "obs_peak": v.observed.max(),
                "peak": v.sim.max(),
                "lag_h": (v.sim.argmax() - v.observed.argmax()) / 2,
                "obs_volume_m3": v.observed.sum() * 1800,
                "sim_volume_m3": v.sim.sum() * 1800,
                "rmse": np.sqrt(((v.sim - v.observed) ** 2).mean()),
            }
        )
    write("blocks_summary", peaks)


if __name__ == "__main__":
    process(Path(sys.argv[1]))
