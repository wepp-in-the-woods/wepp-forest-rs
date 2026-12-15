"""Render the Cedar Creek hydrographs from archived daily mean flow."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import dates
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullLocator, StrMethodFormatter
from score import DAYS, TEST, TRAIN

HERE = Path(__file__).resolve().parent
OBS, BASE, CAL = "Observed", "Default", "Calibrated"
INK, SLATE, GRID = "#16283C", "#496074", "#DCE5EA"
TEAL, ORANGE, BLUE = "#007F79", "#BD581C", "#608FB9"
STYLES = {
    OBS: {"color": INK, "lw": 1.85, "zorder": 4},
    BASE: {"color": ORANGE, "lw": 1.65, "ls": (0, (4, 2)), "zorder": 2},
    CAL: {"color": TEAL, "lw": 1.95, "zorder": 3},
}
FLOW = list(STYLES)
PERIODS = {"Calibration": TRAIN, "Validation": TEST}


def page(number, title, takeaway, footnote):
    fig = plt.figure(figsize=(13, 8.2))
    fig.text(
        0.077,
        0.947,
        "CEDAR CREEK   /   OREGON      •      USGS 14139700",
        size=10,
        weight="bold",
        color=TEAL,
    )
    handles = [Line2D([], [], label=label, **style) for label, style in STYLES.items()]
    fig.legend(
        handles=handles,
        labels=["USGS observed", "WEPP default", "WEPP calibrated"],
        loc="center right",
        bbox_to_anchor=(0.978, 0.954),
        ncol=3,
        frameon=False,
        handlelength=2.6,
        columnspacing=1.8,
        fontsize=10.5,
    )
    fig.text(0.075, 0.878, title, size=23, weight="bold")
    fig.text(0.077, 0.832, takeaway, size=12, color=SLATE)
    fig.add_artist(
        Line2D(
            [0.077, 0.97], [0.074, 0.074], transform=fig.transFigure, color=GRID, lw=1
        )
    )
    fig.text(0.077, 0.036, footnote, size=10, color=SLATE)
    fig.text(
        0.97,
        0.036,
        f"WEPP Forest Rust     /     {number:02d}",
        ha="right",
        size=9.5,
        weight="bold",
        color=SLATE,
    )
    return fig


def series(ax, frame, width=1):
    for name, style in STYLES.items():
        (line,) = ax.plot(frame.index, frame[name], **style)
        line.set_linewidth(style["lw"] * width)
    ax.set_xlim(frame.index[0], frame.index[-1])
    ax.grid(axis="y", color=GRID, lw=0.75)
    ax.set_axisbelow(True)


def log_axis(ax, limits, ticks):
    ax.set_yscale("log")
    ax.set_ylim(*limits)
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    ax.yaxis.set_minor_locator(NullLocator())


def monthly(data):
    periods = {}
    for label, span in PERIODS.items():
        groups = data.loc[span, FLOW].resample("MS")
        means = groups.mean()
        periods[label] = means[groups.size() == means.index.days_in_month]
    validation = periods["Validation"]
    errors = validation[[BASE, CAL]].sub(validation[OBS], axis=0).abs()
    closer = (errors[CAL] < errors[BASE]).sum()
    fig = page(
        1,
        "Monthly discharge across the study period",
        f"The calibrated run was closer to the gauge than the default in {closer} of {len(validation)} complete validation months.",
        "Means of daily discharge for complete months only. The 1980–81 warm-up and partial September 2003 are excluded.",
    )
    axes = fig.subplots(2, 1, sharey=True)
    fig.subplots_adjust(left=0.077, right=0.97, bottom=0.15, top=0.755, hspace=0.5)
    for ax, (label, means) in zip(axes, periods.items()):
        start, end = means.index[0], means.index[-1] + pd.offsets.MonthBegin()
        means.index = means.index + pd.to_timedelta(
            means.index.days_in_month / 2, unit="D"
        )
        series(ax, means)
        ax.set_xlim(start, end)
        ax.set_ylim(0, 8)
        ax.set_yticks(range(0, 9, 2))
        ax.set_ylabel("Mean flow (m³/s)")
        ax.set_xticks(pd.date_range(start, end, freq="YS", inclusive="left"))
        ax.xaxis.set_major_formatter(dates.DateFormatter("%Y"))
        ax.grid(axis="x", color=GRID, lw=0.55)
        ax.set_title(label, loc="left", pad=10)
        ax.set_title(
            f"{means.index[0]:%b %Y} – {means.index[-1]:%b %Y}    /    {len(means)} months",
            loc="right",
            size=10.5,
            color=SLATE,
            weight="normal",
            pad=10,
        )
    return fig


def water_year(data):
    # Show the entire water year containing the largest validation daily mean.
    day = data.loc[TEST, OBS].idxmax()
    year = day.year + int(day.month >= 10)
    flow = data.loc[f"{year - 1}-10-01" : f"{year}-09-30"]
    assert len(flow) == 366 and flow.estimated.sum() == 0
    peak = flow.loc[day]
    fig = page(
        2,
        f"Daily precipitation and streamflow in water year {year}",
        f"On {day:%d %B %Y}, the gauge recorded {peak[OBS]:.2f} m³/s. The calibrated run reached {peak[CAL]:.2f} m³/s that day.",
        "Precipitation is area-weighted GridMET input. The logarithmic flow axis shows winter floods and summer recessions together.",
    )
    rain, ax = fig.subplots(2, 1, sharex=True, gridspec_kw={"height_ratios": [1, 3.25]})
    fig.subplots_adjust(left=0.092, right=0.97, bottom=0.163, top=0.772, hspace=0.085)
    rain.bar(flow.index, flow.precip_mm, width=0.95, color=BLUE, linewidth=0)
    rain.set_ylim(200, 0)
    rain.set_yticks([0, 100, 200])
    rain.set_ylabel("Precipitation\n(mm/day)")
    rain.grid(axis="y", color=GRID, lw=0.6)
    rain.set_axisbelow(True)
    rain.spines["bottom"].set_visible(False)
    series(ax, flow, 0.91)
    log_axis(ax, (0.08, 65), [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50])
    ax.set_ylabel("Daily mean flow (m³/s)")
    ax.xaxis.set_major_locator(dates.MonthLocator())
    ax.xaxis.set_major_formatter(dates.DateFormatter("%b"))
    ax.set_xlabel(f"October {year - 1} – September {year}", labelpad=8)
    for panel in (rain, ax):
        panel.grid(axis="x", color=GRID, lw=0.55)
        panel.axvline(day, color=SLATE, ls=":", lw=1, zorder=1)
    ax.scatter(day, peak[OBS], s=40, c=INK, zorder=5, edgecolor="white")
    ax.annotate(
        f"{day:%d %b}    {peak[OBS]:.2f} m³/s",
        xy=(day, peak[OBS]),
        xytext=(36, -2),
        textcoords="offset points",
        va="center",
        weight="bold",
        size=10,
        arrowprops={"arrowstyle": "-", "color": SLATE},
    )
    return fig


def floods(data):
    fig = page(
        3,
        "Floods at the gauge and in the calibrated run",
        "The largest observed and simulated daily flows occurred on different dates in both periods.",
        "Each plot spans 14 days before to 21 days after the marked date. Labels give the daily means on that date in m³/s.",
    )
    axes = fig.subplots(2, 2, sharey=True)
    fig.subplots_adjust(
        left=0.077, right=0.97, top=0.73, bottom=0.148, hspace=0.66, wspace=0.17
    )
    for row, (label, span) in zip(axes, PERIODS.items()):
        for ax, col, which in zip(row, [OBS, CAL], ["observed", "calibrated"]):
            date = data.loc[span, col].idxmax()
            window = data.loc[
                date - pd.Timedelta(days=14) : date + pd.Timedelta(days=21)
            ]
            assert window.estimated.sum() == 0
            series(ax, window)
            ax.set_ylim(0, 46)
            ax.set_yticks(range(0, 41, 10))
            ax.set_xticks(window.index[::7])
            ax.xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
            ax.axvline(date, lw=1, ls=":", color=SLATE)
            ax.set_title(
                f"{label}   /   Highest {which} daily flow",
                loc="left",
                pad=14,
                size=12.5,
            )
            for name in FLOW:
                val = window.loc[date, name]
                ax.scatter(
                    date,
                    val,
                    s=35,
                    color=STYLES[name]["color"],
                    zorder=5,
                    edgecolors="white",
                    linewidth=0.85,
                )
            ax.text(
                0.97,
                0.96,
                f"{date:%d %b %Y}",
                ha="right",
                va="top",
                transform=ax.transAxes,
                size=10.5,
                weight="bold",
            )
            for j, name in enumerate(FLOW):
                ax.text(
                    0.97,
                    0.82 - 0.115 * j,
                    f"{name}    {window.loc[date, name]:.2f}",
                    ha="right",
                    va="top",
                    transform=ax.transAxes,
                    size=9.8,
                    weight="bold",
                    color=STYLES[name]["color"],
                )
        row[0].set_ylabel("Daily mean flow (m³/s)")
    return fig


def summers(data):
    years = range(int(TEST.start[:4]), int(TEST.stop[:4]) + 1)
    fig = page(
        4,
        "Summer flow in the nine validation years",
        "The calibrated run overestimated median flow in every summer shown.",
        "Each panel covers 1 July – 29 September on the same logarithmic scale. Shading marks estimated USGS values in 1995.",
    )
    axes = fig.subplots(3, 3, sharey=True)
    fig.subplots_adjust(
        left=0.077, right=0.97, bottom=0.14, top=0.75, hspace=0.58, wspace=0.16
    )
    for ax, year in zip(axes.flat, years):
        f = data.loc[f"{year}-07-01" : f"{year}-09-29"]
        assert len(f) == 91
        med = f[FLOW].median()
        assert med[CAL] > med[OBS]
        series(ax, f, 0.8)
        log_axis(ax, (0.13, 4), [0.2, 0.5, 1, 2, 4])
        ax.xaxis.set_major_locator(dates.MonthLocator())
        ax.xaxis.set_major_formatter(dates.DateFormatter("%b"))
        ax.set_title(str(year), loc="left", size=12.5, pad=8)
        ax.set_title(
            f"Median    {med[OBS]:.2f} observed    /    {med[CAL]:.2f} calibrated",
            loc="right",
            size=9,
            color=SLATE,
            weight="normal",
            pad=9,
        )
        ax.fill_between(
            f.index,
            0,
            1,
            where=f.estimated.eq(1),
            step="mid",
            color="#EAF0F5",
            transform=ax.get_xaxis_transform(),
            zorder=-1,
        )
    axes[1, 0].set_ylabel("Daily mean flow (m³/s)")
    return fig


def render(csv, output):
    data = pd.read_csv(csv, index_col="date", parse_dates=["date"])
    assert data.index.equals(DAYS)
    evaluated = data.loc[TRAIN.start : TEST.stop]
    assert (evaluated[FLOW] > 0).all().all() and (evaluated.precip_mm >= 0).all()
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": ["Lato", "DejaVu Sans"],
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.labelsize": 11,
            "axes.labelpad": 10,
            "axes.titleweight": "bold",
            "axes.titlesize": 14,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#ACBCC7",
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 6,
            "ytick.major.pad": 6,
            "lines.solid_capstyle": "round",
            "pdf.fonttype": 42,
            "path.simplify": False,
        }
    )
    with PdfPages(
        output / "cedar-creek-hydrographs.pdf",
        metadata={"Title": "Cedar Creek hydrographs", "CreationDate": None},
    ) as pdf:
        for chart in (monthly, water_year, floods, summers):
            fig = chart(data)
            fig.savefig(output / f"{chart.__name__}.png", dpi=180)
            pdf.savefig(fig)
            plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=HERE / "daily.csv")
    parser.add_argument("--output", type=Path, default=HERE / "hydrographs")
    args = parser.parse_args()
    render(args.csv, args.output)
