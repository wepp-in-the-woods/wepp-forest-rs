"""Physical consequences on unchanged timestamps, including adverse outliers."""

from cases import HERE
from scores import save
import pandas as pd
import numpy as np


def load(key):
    return pd.read_csv(HERE / (key + ".csv"))


def main():
    ys0 = load("years").set_index(["model", "year"])
    ss0 = load("season").set_index(["model", "period"])
    flood = load("floods").query("pool=='all'").set_index(["model", "date"])
    storm = load("storms").set_index(["model", "event"])
    snow = (
        load("grids")
        .query("source=='ASO' and group=='all' and close==end")
        .set_index(["model", "end"])
    )
    sites = load("stations").set_index(["model", "site", "hill"])
    records = []
    for r in load("headroom").itertuples():
        a, b = r.left, r.right
        ys = ys0 if a != "Q25" else load("common_years").set_index(["model", "year"])
        ss = ss0 if a != "Q25" else load("common_season").set_index(["model", "period"])

        def add(what, target, x, y, z, bound, unit):
            delta = abs(x - y) if z is None else abs(x - z) - abs(y - z)
            records.append(
                dict(
                    pair=r.pair,
                    left=a,
                    right=b,
                    measure=what,
                    target=target,
                    unit=unit,
                    candidate=x,
                    reference=y,
                    observed=z,
                    change=delta,
                    limit=bound,
                    flag=delta > bound,
                )
            )

        for s in ["annual", "Nov–Mar", "Apr–Jul", "Aug–Oct"]:
            x, y, o = [ss.loc[k, s] for k in (a, b, "obs")]
            add(
                "Volume",
                s,
                x.runoff,
                y.runoff,
                o.runoff,
                25 if s == "annual" else 15,
                "mm",
            )
            if s == "Aug–Oct":
                add("Low flow", s, x.p10, y.p10, o.p10, 0.02, "m³/s")
                add("September water", "September", x.sept, y.sept, None, 15, "mm")
            if s != "annual":
                for k in ["liquid", "et"]:
                    add(k, s, x[k], y[k], None, 15, "mm")
        for k in ["centroid", "half"]:
            x, y = [(ys.loc[m][k] - ys.loc["obs"][k]).abs().mean() for m in (a, b)]
            add(k + " MAE", "Apr–Jul", x, y, 0, 2, "days")
        for t, x in flood.loc[a].iterrows():
            y = flood.loc[b, t]
            add("Daily peak", t, x.best, y.best, x.obs, x.obs * 0.1, "m³/s")
            add("Daily lag", t, x.lag, y.lag, 0, 1, "days")
            for f, z, what in [("sim7", "obs7", "Week"), ("sim3", "obs3", "Recession")]:
                add(
                    what, t, x[f] / 1e6, y[f] / 1e6, x[z] / 1e6, 0.1 * x[z] / 1e6, "Mm³"
                )
        for t, x in storm.loc[a].iterrows():
            y = storm.loc[b, t]
            add("Half-hour peak", t, x.peak, y.peak, x.obs, x.obs * 0.1, "m³/s")
            add("Half-hour lag", t, x.lag_h, y.lag_h, 0, 3, "h")
        for t, x in snow.loc[a].iterrows():
            y = snow.loc[b, t]
            add("ASO SWE", t, x.swe_mm, y.swe_mm, x.grid_mm, 10, "mm")
            add("ASO depth", t, x.depth_m, y.depth_m, x.grid_depth_m, 0.05, "m")
        for (s, h), x in sites.loc[a].iterrows():
            y = sites.loc[b, s, h]
            add("Peak SWE MAE", f"{s} / H{h}", x.peak_mae, y.peak_mae, 0, 25, "mm")
            add("Melt-out MAE", f"{s} / H{h}", x.melt_mae, y.melt_mae, 0, 5, "days")
    tab = save("screens", records)
    assert np.isfinite(tab[["candidate", "reference", "change", "limit"]]).all().all()
    print(tab.groupby("pair").flag.agg(["sum", "count"]))


if __name__ == "__main__":
    main()
