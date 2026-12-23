"""Summarize paired years and verify cross-table identities on saved S13 results."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def summarize(years):
    for (site, hill, lag), z in years.groupby(["site", "hill", "lag"], sort=False):
        for mode in "DS":
            for key in (
                "peak",
                "peak_date",
                "on_peak",
                "mar",
                "gone",
                "dry_change",
                "pre_p",
                "spring_p",
            ):
                a, b = z["obs_" + key], z[mode + "_" + key]
                stats = {}
                if key in ("peak_date", "gone"):
                    diff = (pd.to_datetime(b) - pd.to_datetime(a)).dt.days.dropna()
                else:
                    diff = b - a
                    stats = {"obs": a.mean(), "model": b.mean()}
                yield dict(
                    site=site,
                    hill=hill,
                    lag=lag,
                    mode=mode,
                    quantity=key,
                    n=len(diff),
                    **stats,
                    mean=diff.mean(),
                    q25=diff.quantile(0.25),
                    median=diff.median(),
                    q75=diff.quantile(0.75),
                    negative=(diff < 0).sum(),
                    positive=(diff > 0).sum(),
                )


def verify(out, basin):
    annual = pd.read_csv(out / "years.csv")
    assert not annual.duplicated(["site", "hill", "lag", "wy"]).any()
    for mode in "DS":
        for period in ["pre", "spring"]:
            # Reconstruct from summed native-precision hill fields, report the residual.
            inputs = annual[mode + "_" + period + "_p"]
            change = (
                annual[mode + "_on_peak"] - annual[mode + "_open"]
                if period == "pre"
                else annual[mode + "_spring_change"]
            )
            rem = inputs - change - annual[mode + "_" + period + "_rm"]
            print(mode, period, "max |snow residual| (mm)", rem.abs().max())
    pd.DataFrame(summarize(annual)).to_csv(
        out / "spread.csv", index=False, float_format="%.10g"
    )
    samples = pd.read_csv(out / "samples.csv")
    keys = ["site", "hill", "kind"]
    spells = pd.read_csv(out / "spell_summary.csv").groupby(keys).sum(numeric_only=True)
    z = (
        samples.query('lag==0 and period=="NM" and sample=="all"')
        .set_index(keys)
        .sort_index()
    )
    assert spells.index.equals(z.index)
    for key in [
        "days",
        "strict",
        "gain_gt_p",
        "obs_change",
        "D_change",
        "S_change",
        "D_rm",
        "S_rm",
    ]:
        # Four thermal bins and the aggregate each carry ten significant digits.
        np.testing.assert_allclose(z[key], spells[key], atol=5 * 0.000005, rtol=0)
    years = pd.read_csv(basin / "years.csv").query('period=="Apr-Jul"')
    for mode in "DS":
        y = years[years["mode"] == mode].set_index("year")
        enough = y[y.liquid >= y.gauge]
        print(
            mode,
            "spring RM >= gauge",
            len(enough),
            "with outlet below gauge",
            (enough.error < 0).sum(),
        )
        a = annual.query("lag==0").join(y.error, on="wy", validate="many_to_one")
        for pair, g in a.groupby(["site", "hill"]):
            high = g[g[mode + "_mar"] >= g.obs_mar]
            print(
                mode,
                pair,
                "March >= station",
                len(high),
                "with spring deficit",
                (high.error < 0).sum(),
            )
    ev = pd.read_csv(out / "events.csv").query("lag==0")
    daily = (
        pd.read_csv(out / "days.csv").set_index(["site", "hill", "date"]).sort_index()
    )
    for row in ev.itertuples():
        window = daily.loc[row.site, row.hill].loc[row.start : row.end]
        assert len(window) == len(pd.date_range(row.start, row.end))
        for col in [
            "obs_p",
            "D_p",
            "S_p",
            "obs_change",
            "D_change",
            "S_change",
            "D_rm",
            "S_rm",
        ]:
            # Up to seven daily terms and one event, all <1000 mm, 10 significant digits.
            np.testing.assert_allclose(
                getattr(row, col),
                window[col].sum(skipna=False),
                atol=(len(window) + 1) * 5e-8,
                rtol=0,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snow", type=Path)
    p.add_argument("outlet", type=Path)
    args = p.parse_args()
    verify(args.snow, args.outlet)
