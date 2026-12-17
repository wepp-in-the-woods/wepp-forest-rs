"""Prepare the two release figures from compare.py's paired daily histories."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import dates

here = Path(__file__).resolve().parent
spec = [
    (
        "black",
        "1986-02-11",
        "1986-03-16",
        ["new-t1p115_q", "new-t15p120_q"],
        ["−1 °C, +15%", "−1.5 °C, +20%"],
    ),
    (
        "cedar",
        "1999-11-16",
        "1999-12-06",
        ["new-rock1250_q", "new-rock625_q"],
        ["Bedrock ×0.125", "Bedrock ×0.0625"],
    ),
]
for site, start, end, trials, trial_labels in spec:
    path = here / (site + "-plot.csv")
    cols = ["q", "old-ref_q", "new-ref_q", *trials]
    if len(sys.argv) > 1:
        df = pd.read_csv(
            Path(sys.argv[1]) / (site + "-daily.csv"),
            index_col="date",
            parse_dates=True,
        )
        later = df.loc[df.period == "test", cols]
        monthly = later.groupby(later.index.month).mean()
        event = later.loc[start:end].copy()
        event.index = event.index.strftime("%Y-%m-%d")
        pd.concat([monthly, event]).to_csv(
            path, index_label="month_or_date", float_format="%.10g"
        )
    df = pd.read_csv(path, index_col=0)
    fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.05))
    fig.subplots_adjust(left=0.11, right=0.955, top=0.812, bottom=0.093, hspace=0.57)
    ink = "#172d40"
    for j, ax in enumerate(axes):
        y = df.iloc[:12] if j == 0 else df.iloc[12:]
        x = range(1, 13) if j == 0 else pd.to_datetime(y.index)
        for i, (col, label, color, style) in enumerate(
            zip(
                cols,
                ["Gauge", "1.0.0", "1.1.0", *trial_labels],
                [ink, "#5266ad", "#b64e1a", "#007b66", "#8c3979"],
                ["-", "--", ":", (0, (4, 1, 1, 1)), "-"],
                strict=True,
            )
        ):
            ax.plot(
                x,
                y[col],
                label=label,
                color=color,
                ls=style,
                lw=[1.65, 1.3, 2.0, 1.4, 1.25][i],
                zorder=[2, 4, 5, 3, 1][i],
            )
        ax.set_ylim(bottom=0)
        ax.margins(x=0.015)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce5e9", lw=0.65)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(labelsize=8, length=0, pad=4, colors=ink)
        ax.set_ylabel("Flow (m³/s)", fontsize=8, color=ink)
        if j == 0:
            title = "Mean daily flow by month, " + (
                "1986–1992" if site == "black" else "1995–2003"
            )
            ax.set_xticks(
                range(1, 13),
                [
                    "Jan",
                    "Feb",
                    "Mar",
                    "Apr",
                    "May",
                    "Jun",
                    "Jul",
                    "Aug",
                    "Sep",
                    "Oct",
                    "Nov",
                    "Dec",
                ],
            )
        else:
            title = "Daily mean flow, " + (
                "February and March 1986"
                if site == "black"
                else "November and December 1999"
            )
            ax.xaxis.set_major_locator(
                dates.DayLocator(interval=5 if site == "black" else 4)
            )
            ax.xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
        ax.set_title(title, fontsize=9.2, color=ink, weight="bold", loc="left", pad=5)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper center",
        ncol=5,
        fontsize=8,
        frameon=False,
        columnspacing=1.3,
        handlelength=2.1,
        handletextpad=0.45,
    )
    fig.savefig(here / (site + "-report.png"), dpi=300)
    plt.close(fig)
