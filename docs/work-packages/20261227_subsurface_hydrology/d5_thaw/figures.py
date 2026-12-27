"""Display the hourly frost trace and a warm storm with differing supply timing."""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def column(work, clock):
    parent = pd.read_csv(
        Path(__file__).resolve().parents[1] / "d5_sensitivity/heat.csv"
    )
    parent = parent.loc[parent.clock == clock]
    rows = []
    with (work / f"integrated/1-{clock}/cedar/D-room-40/1.log").open() as stream:
        current = None
        for line in stream:
            if line.startswith("OPEN,"):
                _, day, col, *_ = line.split(",")
                current = int(col) == 25 and 34 <= int(day) <= 44
                hour = 0
                melt = 0
            elif line.startswith("CLOSE,"):
                current = None
            elif current and line.startswith("MELT,"):
                fields = line.split(",")
                assert fields[1] == day and melt == 0
                melt = float(fields[8]) - float(fields[9])
            elif current and line.startswith("HOUR,"):
                _, d, _, _, _, front, _, ice, _ = line.split(",")
                assert d == day
                hour += 1
                rows.append([int(day), hour, float(front), float(ice), melt])
                melt = 0
    trial = pd.DataFrame(
        rows,
        columns=["day", "hour", "front_end_m", "surface_ice_end_m", "special_melt_m"],
    )
    paired = parent[["day", "hour", "clock", "front_end_m", "surface_ice_end_m"]].merge(
        trial, on=["day", "hour"], validate="one_to_one", suffixes=("_parent", "_trial")
    )
    assert len(paired) == 11 * 24 and (paired.groupby("day").size() == 24).all()
    return paired


def panels(title, subtitle, labels, units):
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.12, right=0.96, top=0.78, bottom=0.14, hspace=0.45)
    ink = "#17283c"
    fig.text(0.065, 0.92, title, size=18, color=ink, weight="bold")
    fig.text(
        0.065,
        0.86,
        subtitle,
        size=12,
        color=ink,
    )

    for ax, label in zip(axes, labels, strict=True):
        ax.set_title(label, loc="left", size=11, weight="bold", color=ink)
        ax.set_ylabel(units)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dae1eb")
        ax.spines[["left", "top", "right"]].set_visible(False)
        ax.spines["bottom"].set_color("#dae1eb")
        ax.tick_params(length=0, pad=5)

    return fig, axes


def legend(axes):
    axes[0].legend(
        ncol=2, loc="lower right", bbox_to_anchor=(1, 1), frameon=False, borderaxespad=0
    )


def plot(work):
    pairs = pd.concat([column(work, k) for k in (8, 16)])
    pairs.to_csv(work / "ice.csv", index=False, float_format="%.12g")

    fig, axes = panels(
        "When the surface ice clears",
        "Cedar synthetic plane  ·  2 m soil  ·  column 25 at 48–50 m  ·  February 1997",
        ["8 intervals per hour", "16 intervals per hour"],
        "Ice (mm)",
    )
    for ax, (_, series) in zip(axes, pairs.groupby("clock"), strict=True):
        time = series.day - 31 + series.hour / 24
        ax.plot(
            time,
            1000 * series.surface_ice_end_m_parent,
            "--",
            color="#4c51a5",
            label="Original",
            lw=2,
        )
        ax.plot(
            time,
            1000 * series.surface_ice_end_m_trial,
            color="#00776d",
            label="Surface thaw",
            lw=2,
        )
    legend(axes)
    axes[-1].set_xticks(range(3, 15))
    axes[-1].set_xlim(3, 14)
    axes[-1].set_xlabel("February day at midnight")
    fig.savefig(work / "ice.png", dpi=160)
    plt.close(fig)

    supply = pd.read_csv(work / "supply.csv")
    day = supply[(supply.date == "1999-02-24") & supply.path.str.endswith("room-80")]
    fig, axes = panels(
        "A larger hourly peak with similar daily runoff",
        "Cedar synthetic plane  ·  1 m soil  ·  8 intervals per hour  ·  February 24, 1999",
        ["Net surface supply", "Outlet runoff"],
        "Hourly rate (mm/h)",
    )
    for ax, field in zip(axes, ["net_mm", "surface_mm"], strict=True):
        for arm, label, style, color in [
            ("parent", "Original", "--", "#4c51a5"),
            ("trial", "Surface thaw", "-", "#00776d"),
        ]:
            series = day[day.arm == arm]
            assert series.hour.tolist() == list(range(1, 25))
            ax.stairs(
                series[field],
                range(25),
                baseline=None,
                label=label,
                color=color,
                linestyle=style,
                lw=2,
            )
    legend(axes)
    axes[-1].set_xticks(range(0, 25, 2))
    axes[-1].set_xlim(0, 24)
    axes[-1].set_xlabel("Hours after midnight")
    fig.savefig(work / "storm.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
