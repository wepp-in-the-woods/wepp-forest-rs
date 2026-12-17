"""Render the matched-run review from review_data.py and compare.sh output."""
import argparse
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

HERE = Path(__file__).resolve().parent
INK, MUTED, LINE = "#142e43", "#435e71", "#d6e1e7"
OLD, NEW, MID = "#ad4d24", "#006e73", "#706098"
BLUE, LIGHT = "#4574bb", "#e8f0fc"
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
                     "text.color": INK, "axes.labelcolor": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.edgecolor": LINE, "xtick.color": MUTED, "ytick.color": MUTED,
                     "xtick.major.size": 0, "ytick.major.size": 0, "pdf.fonttype": 42})


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def page(number, topic, title, subtitle):
    f = plt.figure(figsize=(12, 7.2))
    f.text(.055, .93, f"WEPP–FOREST     /     {topic.upper()}", color=NEW, size=11, weight="bold")
    f.text(.95, .93, f"{number:02}    /    04", ha="right", color=MUTED, size=11)
    f.text(.055, .856, title, size=24, weight="bold")
    f.text(.055, .80, subtitle, size=13, color=MUTED)
    f.add_artist(Line2D([.055, .95], [.085, .085], color=LINE, lw=1))
    f.text(.055, .036, "1.0.0   122577e      /      Midnight rollover   aefa586", size=10, color=MUTED)
    f.text(.95, .036, "Simulated results     •     16 December 2026", size=10, color=MUTED, ha="right")
    return f


def winter(data):
    f = page(1, "Grand Lake  /  winter", "The last millimeter falls on the next date",
             "A 3 mm storm starts at 22:00. The receiving hour determines rain or snow at a −1 °C threshold.")
    rows = read(data / "winter.csv")
    for index, (case, desc) in enumerate([("cooling", "Cooling    −0.5 → −2 °C"),
                                          ("warming", "Warming    −2 → −0.5 °C")]):
        top = .695 - index * .31
        f.text(.055, top, desc, weight="bold", size=15)
        f.text(.52, top, "Liquid released each hour (mm)", ha="center", color=MUTED)
        f.text(.857, top, "Snow stored at end (mm)", ha="center", color=MUTED)
        ax = f.add_axes([.205, top - .19, .535, .16])
        snow = f.add_axes([.79, top - .19, .147, .16])
        for y, name, col in [(1, "1.0.0", OLD), (0, "rollover", NEW)]:
            a, b = [r for r in rows if r["case"] == case and r["model"] == name]
            values = [float(r[f"slot_{i}_liquid_mm"]) for r in (a, b) for i in range(1, 25)]
            for x, amount in enumerate(values[19:26]):
                ax.barh(y, .96, left=x+.02, height=.83, color=col if amount else "#eef3f5")
                ax.text(x+.5, y, f"{amount:g}", ha="center", va="center", weight="bold",
                        color="white" if amount else "#718798", size=14)
            end = float(b["end_swe_mm"])
            snow.barh(y, end, height=.54, color=col)
            snow.text(end+.1, y, f"{end:.0f}", color=col, weight="bold", va="center")
        for a in (ax, snow):
            a.set_ylim(-.5, 1.5)
            a.spines["bottom"].set_visible(False)
        snow.set(xlim=(0, 3.6), xticks=[], yticks=[])
        ax.set(xlim=(0, 7), yticks=[1, 0], yticklabels=["1.0.0", "Rollover"],
               xticks=range(8), xticklabels=[f"{t%24:02}:00" for t in range(19, 27)])
        ax.axvline(5, lw=2.3, c=INK)
        ax.get_xticklabels()[5].set_color(INK)
        ax.get_xticklabels()[5].set_weight("bold")
    f.text(.055, .118, "1.0.0 moved this storm to 20:00–23:00. Rollover keeps 22:00–01:00. Both runs start with bare ground.",
           size=12, color=MUTED)
    return f


def channel(data):
    f = page(2, "Grand Lake  /  channel outlet", "Only the regenerated pass removes early export",
             "An 80 mm storm runs from 23:30 to 00:30. The first two runs use the same hourly hillslope pass.")
    points, budgets = read(data / "channel.csv"), read(data / "budget.csv")
    axes = [f.add_axes([.08, .245, .385, .36]), f.add_axes([.56, .245, .385, .36])]
    names = ["1.0.0 router  ·  hourly 2.1", "Rollover  ·  hourly 2.1", "Rollover  ·  600 s 2.2"]
    colors, styles = [OLD, MID, NEW], ["--", ":", "-"]
    f.legend([Line2D([], [], lw=3, color=c, ls=s) for c, s in zip(colors, styles)], names,
             loc="center", bbox_to_anchor=(.50, .729), ncol=3, frameon=False)
    for r, c, style in zip(budgets, colors, styles):
        sample = [p for p in points if (p["model"], p["hbp"]) == (r["model"], r["hbp"])]
        times = np.array([int(p["end_min"]) for p in sample])
        kg = np.cumsum([float(p["sediment_kg"]) for p in sample])
        q = [float(p["mean_m3_s"]) for p in sample]
        axes[0].plot(times[times <= -30], kg[times <= -30], marker="o", ms=5, color=c, ls=style, lw=2.7)
        axes[0].text(-28, float(r["through_onset_kg"]), f'{float(r["through_onset_kg"]):.2f} kg',
                     va="center", color=c, weight="bold")
        axes[1].stairs(q, np.r_[times[0]-10, times], baseline=None, color=c, ls=style, lw=2.6)
    for a, title, ticks in zip(axes, ["Sediment before onset (kg, cumulative)", "Mean discharge per 10 minutes (m³/s)"],
                               [[-60, -50, -40, -30], [-60, -30, 0, 30, 60, 90]]):
        a.set_title(title, loc="left", pad=14, weight="bold", size=13)
        a.set_xticks(ticks, [f"{(t//60)%24:02}:{t%60:02}" for t in ticks], fontsize=11)
        a.grid(axis="y", color=LINE, lw=.8)
        a.set_axisbelow(True)
        a.axvline(-30, color=MUTED, ls="--", lw=1.2, zorder=0)
    axes[0].set(xlim=(-61, -16), ylim=(-3, 45), yticks=[0, 10, 20, 30, 40])
    axes[1].set(xlim=(-60, 90), ylim=(-.04, 1.41), yticks=[0, .3, .6, .9, 1.2])
    axes[1].axvspan(-30, 30, color=LIGHT, zorder=-1)
    axes[1].axvline(0, color=INK, lw=1.3, zorder=0)
    axes[1].text(-26, 1.27, "Rain", color=BLUE, weight="bold")
    f.text(.055, .132, "With 2.2, the first outlet sediment arrives in the interval ending at 23:50. Travel time is model-dependent.",
           color=MUTED)
    return f


def irrigation(data):
    rows = read(data / "irrigation.csv")
    f = page(3, "P2  /  irrigation", "Furrow yield rises even without a midnight crossing",
             "Both furrows receive 66.23 mm in one hour, starting at 00:00 or 23:00. The sprinkler request is 20 mm.")
    for j, (key, title, width, schedules) in enumerate([
        ("irrigation_runoff_mm", "Late furrow runoff (mm)", 7.5, ["furrow-late"]),
        ("irrigation_mm", "Sprinkler delivery (mm)", 24, ["sprinkler-long"]),
        ("sed_leave_kg_m", "Furrow sediment export (kg/m)", 138, ["furrow-early", "furrow-late"])]):
        bottom, height = [(.515, .14), (.225, .14), (.225, .43)][j]
        left = .15 if j < 2 else .64
        ax = f.add_axes([left, bottom, .30, height])
        ax.set_title(title, loc="left", pad=12, weight="bold", size=13)
        labels, ticks = [], []
        for k, sched in enumerate(schedules):
            for offset, name in enumerate(("1.0.0", "rollover")):
                sel = [r for r in rows if r["case"] == sched and r["model"] == name]
                y = -3*k-offset
                labels.append("1.0.0" if not offset else "Rollover")
                ticks.append(y)
                amounts = [float(r[key]) for r in sel]
                total, pos = sum(amounts), 0.
                for x, color in zip(amounts, (INK, "#008c87", "#e4a143")):
                    ax.barh(y, x, .64, left=pos, color=color)
                    if x and sum(v > 0 for v in amounts) > 1 and j != 2:
                        ax.text(pos+x/2, y, f"{x:.2f}", ha="center", va="center", color=INK if color == "#e4a143" else "white", size=10)
                    pos += x
                ax.text(total + width*.025, y, f"{total:.2f}", va="center", weight="bold")
            if j == 2:
                ax.text(-.05, -3*k+.67, sched.split("-")[1].capitalize(), weight="bold", color=NEW)
        ax.set(xlim=(0,width), yticks=ticks, yticklabels=labels, ylim=(ticks[-1]-.65, 1.2 if j==2 else .55))
        ax.grid(axis="x", color=LINE)
        ax.set_axisbelow(True)
    f.legend(handles=[Patch(color=c, label=l) for c, l in zip((INK, "#008c87", "#e4a143"),
             ["Day 150", "Day 151", "Day 152"])], loc="center", bbox_to_anchor=(.5, .733), ncol=3, frameon=False)
    f.text(.055, .123, "The revised transport model raises both yields. Field measurements are needed to assess their magnitude.", color=MUTED)
    return f


def histories(data):
    f = page(4, "Five complete histories  /  hillslope boundary", "Surface delivery changes in both directions",
             "Totals cover each full simulation. Winter timing and the volumes transferred to channels both changed.")
    records = read(data / "histories.csv")
    ax = f.add_axes([.245, .214, .355, .44])
    ax.set(xlim=(-67, 25), ylim=(-.5,4.5))
    ax.set_xticks([-50,-25,0, 25], ["−50%", "−25%", "0", "+25%"])
    ax.grid(axis="x", color=LINE)
    ax.set_axisbelow(True)
    ax.axvline(0, c=INK, lw=1)
    ax.set_yticks([])
    ax.set_title("Change from 1.0.0", weight="bold", pad=16, size=13)
    f.text(.055, .685, "History", weight="bold")
    f.text(.795, .727, "Surface volume (m³)", weight="bold", ha="center")
    for x, label, c in [(.762, "1.0.0", OLD), (.943, "Rollover", NEW)]:
        f.text(x, .685, label, ha="right", weight="bold", color=c)
    for y, r in enumerate(records):
        old, new = float(r["old_m3"]), float(r["new_m3"])
        delta = (new/old - 1)*100
        ax.plot([0,delta], [4-y]*2, c=NEW, lw=3.5)
        ax.scatter(delta, 4-y, s=83, color=NEW)
        sign = 1 if delta>=0 else -1
        ax.text(delta + sign*2,4-y,f"{delta:+.2f}%",ha="left" if sign>0 else "right",va="center",weight="bold")
        yy = .214+.44*(4.5-y)/5
        f.text(.055, yy, r["history"], va="center", weight="bold")
        f.text(.762, yy, f"{old:,.2f}", ha="right", va="center", color=OLD)
        f.text(.943, yy, f"{new:,.2f}", ha="right", va="center", color=NEW)
    f.text(.055, .115, "McCall changes little in total, but its largest daily difference is −787 m³. These are modeled volumes.", color=MUTED)
    return f


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path, nargs="?", default=HERE)
    root = p.parse_args().data
    with PdfPages(root / "midnight-rollover.pdf", metadata={"CreationDate": None,
                  "Title": "Midnight rollover compared with WEPP-Forest 1.0.0"}) as pdf:
        for draw in (winter, channel, irrigation, histories):
            fig = draw(root)
            fig.savefig(root / (draw.__name__ + ".png"), dpi=150)
            pdf.savefig(fig)
            plt.close(fig)
