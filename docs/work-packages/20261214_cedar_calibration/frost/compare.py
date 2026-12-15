"""Compare matching Cedar trials with and without the V7778 hillslope switch."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import dates

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import DAY_SECONDS, DAYS, TEST, TRAIN, metrics


def daily(path):
    d = pd.read_csv(path, index_col="date", parse_dates=True)
    assert d.index.equals(DAYS)
    return d


def write(df, path):
    df.to_csv(path, index=False, float_format="%.12g")


def compare(work):
    off = daily(HERE.parent / "daily.csv")
    on = daily(work / "daily.csv")
    for field in ["Observed", "precip_mm", "estimated"]:
        pd.testing.assert_series_equal(off[field], on[field], check_exact=True)
    # Keep the two parameter sets paired across both experiments.
    for folder in [HERE.parent, work]:
        assert pd.read_csv(folder / "training.csv").iloc[0]["case"] == "base0.12"
    ice = daily(work / "on.csv")
    baseline = daily(work / "off.csv")
    assert (baseline.frozen_mm == 0).all() and (ice.frozen_mm > 0).any()
    assert (ice.swe_mm > 0).any() and (baseline.swe_mm > 0).any()
    rows = []
    skill = []
    for name in ["Default", "Calibrated"]:
        for period, span in [
            ("full", slice(None)),
            ("fit", TRAIN),
            ("validation", TEST),
        ]:
            idx = DAYS[DAYS.slice_indexer(span.start, span.stop)]
            if period != "full":
                winter = idx.month.isin([12, 1, 2])
                for season, days in [
                    ("all", idx),
                    ("Dec-Feb", idx[winter]),
                    ("Mar-Nov", idx[~winter]),
                ]:
                    for mode, df in [("off", off), ("on", on)]:
                        fit = metrics(df.loc[days, name], df.loc[days, "Observed"])
                        skill.append(
                            dict(
                                series=name,
                                period=period,
                                season=season,
                                frost=mode,
                                **fit,
                            )
                        )
            for quantity, col, scale in [
                ("water_m3", name, DAY_SECONDS),
                ("sediment_kg", name + "_sediment_kg", 1),
            ]:
                a = off.loc[idx, col] * scale
                b = on.loc[idx, col] * scale
                assert np.isfinite([a, b]).all() and min(a.min(), b.min()) >= 0
                change = b - a
                date = change.abs().idxmax()
                rows.append(
                    {
                        "series": name,
                        "period": period,
                        "quantity": quantity,
                        "days": len(idx),
                        "off": a.sum(),
                        "on": b.sum(),
                        "net": change.sum(),
                        "pct": 100 * change.sum() / a.sum(),
                        "abs_daily_pct": 100 * change.abs().sum() / a.sum(),
                        "max_date": date.date(),
                        "off_on_date": a[date],
                        "on_on_date": b[date],
                        "delta_on_date": change[date],
                    }
                )
    write(pd.DataFrame(rows), work / "switch.csv")
    write(pd.DataFrame(skill), work / "seasonal.csv")
    figure(work, off, on, ice)


def figure(work, off, on, ice):
    ink = "#16283C"
    blue = "#2473a0"
    teal = "#00796f"
    copper = "#bb551d"
    delta = on.Calibrated - off.Calibrated
    peak = delta.loc[TEST].abs().idxmax()
    window = slice(peak - pd.Timedelta(days=14), peak + pd.Timedelta(days=21))
    days = on.loc[window].index
    plt.rcParams.update(
        {
            "font.family": ["Lato", "DejaVu Sans"],
            "text.color": ink,
            "axes.labelcolor": ink,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#bdccd5",
            "xtick.color": "#435767",
            "ytick.color": "#435767",
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "font.size": 11,
        }
    )
    fig, (flow, change, frozen, snow) = plt.subplots(
        4, 1, sharex=True, figsize=(11, 9), gridspec_kw={"height_ratios": [2, 1, 1, 1]}
    )
    fig.subplots_adjust(left=0.105, right=0.96, top=0.785, bottom=0.14, hspace=0.15)
    fig.text(
        0.105,
        0.94,
        "CEDAR CREEK, OREGON     /     USGS 14139700     •     VALIDATION",
        weight="bold",
        color=teal,
    )
    fig.text(
        0.105,
        0.88,
        "Largest daily flow change with hillslope frost enabled",
        size=20,
        weight="bold",
    )
    fig.text(
        0.105,
        0.833,
        f"On {peak:%d %B %Y}, daily mean flow changed from {off.Calibrated[peak]:.3f} to {on.Calibrated[peak]:.3f} m³/s. The gauge recorded {on.Observed[peak]:.3f} m³/s.",
        size=12,
    )
    flow.fill_between(
        days,
        0,
        1,
        where=on.estimated[days].eq(1),
        step="mid",
        color="#e2ecf3",
        transform=flow.get_xaxis_transform(),
        zorder=-1,
    )
    flow.plot(days, on.Observed[days], color=ink, lw=2, label="USGS observed")
    flow.plot(days, on.Calibrated[days], color=teal, lw=2.6, label="Frost on")
    flow.plot(
        days, off.Calibrated[days], color=copper, lw=1.8, ls="--", label="Frost off"
    )
    flow.set_ylabel("Daily mean flow\n(m³/s)", labelpad=12)
    flow.set_ylim(bottom=0)
    flow.legend(frameon=False, ncol=1, loc="upper right", fontsize=10)
    change.bar(
        days, delta[days], color=np.where(delta[days] >= 0, teal, copper), width=0.84
    )
    change.set_ylabel("On minus off\n(m³/s)", labelpad=12)
    change.axhline(0, color=ink, lw=0.7)
    frozen.fill_between(days, 0, ice.frozen_mm[days], color="#c5e0ef")
    frozen.plot(days, ice.frozen_mm[days], lw=2, color=blue)
    frozen.set_ylabel("Frozen water\nin soil (mm)", labelpad=12)
    frozen.set_ylim(bottom=0)
    snow.fill_between(days, 0, ice.swe_mm[days], color="#dedcf0")
    snow.plot(days, ice.swe_mm[days], lw=2, color="#675698")
    snow.set_ylabel("Snow water\nequivalent (mm)", labelpad=12)
    snow.set_ylim(bottom=0)
    snow.set_xticks(days[::7])
    snow.xaxis.set_major_formatter(dates.DateFormatter("%d %b %Y"))
    for ax in (flow, change, frozen, snow):
        ax.grid(axis="y", color="#dce5ea", lw=0.7)
        ax.set_axisbelow(True)
        ax.axvline(peak, ls=":", color="#607689", lw=1)
        ax.margins(x=0.015)
    fig.align_ylabels()
    fig.text(
        0.105,
        0.035,
        "Shading in the top panel marks estimated USGS flows. Soil ice and snow are area-weighted hillslope means with frost on.",
        size=10,
    )
    fig.savefig(work / "winter.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
