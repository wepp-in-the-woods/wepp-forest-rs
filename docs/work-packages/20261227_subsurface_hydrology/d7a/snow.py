"""Compare ASO at S13 common support and SNOTEL at the original hillslope proxies."""

from pathlib import Path
import sys
from cases import completed
import numpy as np
import pandas as pd
from scores import save, CAL, S13, N5, case_path, NAMES, ARCHIVE
import stage

sys.path.insert(0, str(S13 / "spatial"))
from compare import grid_rows
from hills import table

station = stage.load(S13 / "snow/compare.py")
TERRAIN = Path("/wc1/runs/gr/graceful-ratification")
SNODAS = Path("/tmp/blackwood-check-1vK10b")


def surveys(paths):
    stocks = {k: np.load(folder / "survey.npz") for k, folder in paths.items()}
    raw, cover = grid_rows(
        TERRAIN,
        SNODAS,
        {k: z["swe"] for k, z in stocks.items()},
        {k: z["depth"] for k, z in stocks.items()},
        list(paths),
    )
    assert (
        pd.DataFrame(cover).to_csv(index=False, float_format="%.10g")
        == (S13 / "spatial/coverage.csv").read_text()
    )
    old = pd.read_csv(N5 / "grids.csv")
    df = pd.DataFrame(raw)
    for col in ["start", "end", "close"]:
        df[col] = df[col].astype(str)
    keys = [
        "source",
        "start",
        "end",
        "close",
        "group",
        "cells",
        "grid_mm",
        "grid_positive_pct",
        "grid_depth_m",
    ]
    assert df[keys[:5]].equals(old[keys[:5]])
    for col in ["grid_mm", "grid_depth_m", "N5", "N5_depth_m"]:
        np.testing.assert_allclose(df[col], old[col.replace("N5", "D-both")], rtol=1e-9)
    rows = []
    for k in [*paths, "F"]:
        y = df[keys].copy()
        y["model"] = k
        for suffix, out in [
            ("", "swe_mm"),
            ("_positive_pct", "cover_pct"),
            ("_depth_m", "depth_m"),
        ]:
            y[out] = df[k + suffix] if k != "F" else old.get("F" + suffix, np.nan)
        rows.append(y)
    return pd.concat(rows)


def hill_swe(folder, h):
    dates = CAL[366:] if folder.parents[1].name == "Q25" else CAL
    a = table(
        folder / f"hills/{h}/interchange/H.wat.parquet", ["Area", "Snow-Water"], dates
    )
    return pd.Series(
        np.average(a["Snow-Water"], axis=1, weights=a["Area"][0]), index=dates
    ).loc["1982":]


def station_data(paths, work):
    inv = pd.read_csv(S13 / "snow/inventory.csv")
    annual = pd.read_csv(S13 / "snow/years.csv")
    annual = annual.query("lag==0")
    site_curves = {}
    sim = {}
    rows = []
    for r in inv.itertuples():
        site, h = r.site, r.hill
        obs = station.observations(site).loc[:"2025", "obs_swe"]
        site_curves[f"site{site}"] = obs
        if h not in sim:
            sim[h] = pd.DataFrame({k: hill_swe(p, h) for k, p in paths.items()})
            for k in paths:
                site_curves[f"{k}_{h}"] = sim[h][k]
        mask = annual.query("site==@site and hill==@h")
        for w in mask.itertuples():
            window = slice(f"{w.wy - 1}-10-01", f"{w.wy}-09-30")
            x = obs.loc[window]
            assert x.notna().all() and abs(x.max() - w.obs_peak) < 1.0e-5
            last = station.disappearance(x)
            assert (
                pd.isna(last)
                and pd.isna(w.obs_gone)
                or last == pd.Timestamp(w.obs_gone)
            )
            for k, v in sim[h].loc[window].items():
                end = station.disappearance(v)
                rows.append(
                    dict(
                        site=site,
                        name=r.name,
                        hill=h,
                        km=r.km,
                        station_m=r.station_m,
                        hill_m=r.hill_m,
                        year=w.wy,
                        model=k,
                        peak=v.max(),
                        observed=x.max(),
                        peak_lag=(v.idxmax() - x.idxmax()).days,
                        obs_gone=last,
                        gone=end,
                        lag=(end - last).days,
                        obs_april=x.loc[f"{w.wy}-04-01"],
                        april=v.loc[f"{w.wy}-04-01"],
                        spring_loss=v.loc[f"{w.wy}-04-01"] - v.loc[f"{w.wy}-06-30"],
                        observed_loss=x.loc[f"{w.wy}-04-01"] - x.loc[f"{w.wy}-06-30"],
                    )
                )
    pd.DataFrame(site_curves).to_parquet(work / "site_curves.parquet")
    return pd.DataFrame(rows)


def stations(annual):
    summaries = []
    # Matched melt-out years across every scenario at a station and proxy.
    annual["common"] = (
        annual.groupby(["site", "hill", "year"]).lag.transform("count")
        == annual.model.nunique()
    )
    for (site, h, model), x in annual.groupby(["site", "hill", "model"]):
        r = x.iloc[0]
        e = x.peak - x.observed
        lag = x.loc[x.common, "lag"]
        summaries.append(
            dict(
                site=site,
                hill=h,
                model=model,
                name=r["name"],
                km=r.km,
                station_m=r.station_m,
                hill_m=r.hill_m,
                years=len(e),
                observed=x.observed.mean(),
                peak=x.peak.mean(),
                bias=e.mean(),
                peak_mae=e.abs().mean(),
                peak_lag=x.peak_lag.mean(),
                april_bias=(x.april - x.obs_april).mean(),
                depletion_bias=(x.spring_loss - x.observed_loss).mean(),
                melt_years=len(lag),
                melt_lag=lag.mean(),
                melt_mae=lag.abs().mean(),
            )
        )
    return summaries


def main(w):
    paths = {
        "N5": ARCHIVE,
        **{NAMES.get(k, k): case_path(w, k) for k in completed(w)},
    }
    save("grids", surveys(paths))
    annual = station_data(paths, w)
    save("stations", stations(annual))
    save("station_years", annual)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
