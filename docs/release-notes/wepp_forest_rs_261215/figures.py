"""Build the release illustrations using the retained comparison and study tables."""

import csv
from datetime import date
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

BASE = Path(__file__).resolve().parent
DATA = BASE / "planning/pre-draft/data"
WORK = BASE.parents[1] / "work-packages"
DEST = BASE / "figures"
DEST.mkdir(exist_ok=True)
INK, BLUE, OLD, GREEN = "#183747", "#006C82", "#AB481B", "#2B6552"
SOFT, RULE, GREY, GOLD = "#E7F2F1", "#CDDEDF", "#435E68", "#EDC373"
mpl.rcParams.update(
    {
        "pdf.fonttype": 42,
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "text.color": INK,
        "xtick.color": GREY,
        "ytick.color": GREY,
        "axes.labelcolor": GREY,
        "axes.edgecolor": RULE,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.top": False,
        "axes.titleweight": "bold",
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.axisbelow": True,
    }
)


def table(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


def one(data, **key):
    (row,) = [r for r in data if all(r[k] == val for k, val in key.items())]
    return row


def save(f, name):
    f.savefig(DEST / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None})
    plt.close(f)


def board(h):
    f = plt.figure(figsize=(7, h / 100))
    a = f.add_axes([0, 0, 1, 1], xlim=(0, 700), ylim=(0, h))
    a.axis("off")
    return f, a


def tag(a, x, y, t, c=INK, size=10, align="center", bold=True):
    a.text(
        x,
        y,
        t,
        ha=align,
        va="center",
        size=size,
        weight="bold" if bold else "normal",
        color=c,
        linespacing=1.32,
    )


def arrow(a, p, q, c=BLUE, width=1.6, r=0):
    a.add_patch(
        FancyArrowPatch(
            p,
            q,
            arrowstyle="-|>",
            mutation_scale=10,
            lw=width,
            color=c,
            connectionstyle=f"arc3,rad={r}",
        )
    )


def parity():
    metrics = table(WORK / "20261213_archive_parity/metrics.csv")
    f, ax = board(201)
    fields = [
        ("Runoff  (mm)", "runoff_mm"),
        ("Peak rate  (mm/h)", "peak_mm_h"),
        ("Sediment leaving  (kg/m)", "sed_leave_kg_m"),
        ("Soil water  (mm)", "soil_water_total_mm"),
        ("Deep drainage  (mm)", "deep_percolation_mm"),
    ]
    tag(ax, 0, 189, "Largest daily difference in each history", align="left")
    for x, label, color in [
        (11, "0 to 0.01", BLUE),
        (148, "Above 0.01 to 0.1", "#84BCC0"),
        (370, "Above 0.1", OLD),
    ]:
        ax.add_patch(Rectangle((x - 10, 152), 12, 12, color=color))
        tag(ax, x + 12, 158, label, align="left", size=9, bold=False)
    tag(ax, 626, 158, "At most 0.1", size=9)
    for i, (label, field) in enumerate(fields):
        rows = [r for r in metrics if r["field"] == field]
        assert len(rows) == len({r["id"] for r in rows}) == 1672
        assert sum(int(r["records"]) for r in rows) == 12576520
        v = np.array([float(r["abs_diff"]) for r in rows])
        assert np.isfinite(v).all()
        x, y = 182, 126 - i * 28
        tag(ax, 0, y, label, align="left", size=9, bold=False)
        n1, n2 = np.count_nonzero(v <= 0.01), np.count_nonzero(v <= 0.1)
        for count, color in [(n1, BLUE), (n2 - n1, "#84BCC0"), (len(v) - n2, OLD)]:
            w = 367 * count / len(v)
            ax.add_patch(Rectangle((x, y - 8), w, 16, facecolor=color))
            x += w
        tag(ax, 626, y, f"{n2:,}   ({n2 / len(v):.1%})", size=9)
    save(f, "parity")


def storm():
    study = WORK / "20261214_hourly_event"
    rows = table(study / "extreme.csv")

    def series(run, key):
        part = [r for r in rows if r["run"] == run and r["ofe"] == "5"]
        assert [int(r["hour"]) for r in part] == list(range(1, 12))
        return np.array([float(r[key]) for r in part])

    for key in ("qin_m2_s", "qout_m2_s", "in_kg_m", "width_m"):
        np.testing.assert_array_equal(series("input", key), series("low_kr", key))
    histories = [
        r
        for r in table(study / "verified.csv")
        if r["balance"] == "hourly" and int(r["ofes"]) > 1
    ]
    delta = np.array(
        [
            float(r["sed_leave_kg_m_hourly_total"])
            - float(r["sed_leave_kg_m_prior_total"])
            for r in histories
        ]
    )
    assert (len(delta), sum(delta > 0), sum(delta < 0), sum(delta == 0)) == (
        424,
        352,
        24,
        48,
    )
    for name, unit, labels, values, limit in [
        (
            "hourly",
            "Water flow (liters per second per meter of hillside width)",
            ("Entering the last section", "Leaving the last section"),
            (1000 * series("input", "qin_m2_s"), 1000 * series("input", "qout_m2_s")),
            1.65,
        ),
        (
            "sediment",
            "Sediment leaving the hillside (kg per meter of width in each hour)",
            ("Original soil", "Lower erodibility"),
            (series("input", "out_kg_m"), series("low_kr", "out_kg_m")),
            370,
        ),
    ]:
        f = plt.figure(figsize=(7, 2.58))
        ax = f.add_axes([0.067, 0.185, 0.925, 0.625])
        x = np.arange(1, 12)
        for i, (data, label) in enumerate(zip(values, labels, strict=True)):
            ax.bar(
                x + (i - 0.5) * 0.39,
                data,
                width=0.37,
                color=(BLUE, OLD)[i],
                label=label,
            )
        grid(ax)
        ax.set(
            xticks=x,
            xlim=(0.45, 11.55),
            ylim=(0, limit),
            xlabel="Hour of the simulated day",
        )
        f.text(0.005, 0.924, unit, fontsize=10, weight="bold")
        ax.legend(
            loc="upper right",
            framealpha=1,
            edgecolor="none",
            fontsize=9,
            handlelength=1.6,
        )
        save(f, name)


def path(name, labels, captions):
    f, a = board(111)
    xs = np.linspace(86, 614, 4)
    a.plot([xs[0], xs[-1]], [88, 88], color=RULE, lw=2)
    for i, (x, label, cap) in enumerate(zip(xs, labels, captions, strict=True)):
        c = [GREEN, BLUE, OLD, INK][i]
        a.add_patch(Circle((x, 88), 15, color=c, zorder=3))
        a.text(
            x,
            88,
            str(i + 1),
            color="white",
            weight="bold",
            va="center",
            ha="center",
            size=10,
            zorder=4,
        )
        tag(a, x, 55, label, c)
        tag(a, x, 24, cap, GREY, 9, bold=False)
    save(f, name)


def grid(ax):
    ax.grid(axis="y", lw=0.7, color=RULE)
    ax.tick_params(pad=5)
    ax.set_ylim(bottom=0)


def bars(name, labels, series, fmt, title, height=2.38, extra=1.24):
    f = plt.figure(figsize=(7, height))
    ax = f.add_axes([0.068, 0.202, 0.913, 0.575])
    x = np.arange(len(labels))
    w = 0.74 / len(series)
    for i, (key, c, values) in enumerate(series):
        b = ax.bar(
            x + (i - (len(series) - 1) / 2) * w, values, w * 0.90, label=key, color=c
        )
        ax.bar_label(
            b,
            labels=[format(v, fmt) for v in values],
            padding=3,
            size=8.8,
            weight="bold",
            color=c,
        )
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.53, len(labels) - 0.47)
    ax.set_ylim(0, max(max(v) for _, _, v in series) * extra)
    grid(ax)
    f.text(0.008, 0.925, title, weight="bold", size=10.4)
    f.legend(
        ncol=len(series),
        loc="upper left",
        bbox_to_anchor=(0, 0.898),
        frameon=False,
        handlelength=1.4,
        borderaxespad=0,
    )
    save(f, name)


def numeric():
    water = table("water.csv")

    def pair(cases, item):
        return [
            (
                key,
                c,
                [float(one(water, case=s, ofe="1", quantity=item)[k]) for s in cases],
            )
            for key, c, k in [("WQbeta6", OLD, "beta"), ("Rust 1.0.0", BLUE, "rust")]
        ]

    bars(
        "tile",
        ["0.001 mm/h\nSlow", "0.01 mm/h\nOriginal", "10 mm/h\nFast", "Layer off"],
        pair(
            ["variant/bed-low", "tile/hourly", "variant/bed-high", "variant/bed-open"],
            "tile_mm",
        ),
        ".2f",
        "Hoytville  /  Drainage through the pipe over five years (mm)",
    )
    snow = [
        one(
            table("water.csv"), case="snow/" + str(k), ofe="1", quantity="snow_water_mm"
        )
        for k in [50, 100, 200]
    ]
    assert all(float(row["days"]) == 3652 for row in snow)
    bars(
        "snow",
        ["50 kg/m³\nLight snow", "100 kg/m³\nDefault", "200 kg/m³\nDense snow"],
        [
            ("WQbeta6", OLD, [5.90 * d / 100 for d in [50, 100, 200]]),
            ("Rust 1.0.0", BLUE, [5.90] * 3),
        ],
        ".2f",
        "McCall  /  Water stored after 5.90 mm fell as snow (mm)",
        2.35,
    )
    el = table("element.csv")
    sites = [
        "forest2006/" + x
        for x in ["forest-loam", "high-sev-fire-loam", "high-sev-fire-clay-loam"]
    ]
    bars(
        "fire",
        ["Forest\nLoam", "Severe fire\nLoam", "Severe fire\nClay loam"],
        [
            (key, c, [float(one(el, case=s)[k]) for s in sites])
            for key, c, k in [
                ("WQbeta6", OLD, "beta_sum_kg_m"),
                ("Rust 1.0.0", BLUE, "rust_same_rows_kg_m"),
            ]
        ],
        ".3f",
        "Grand Lake  /  Soil leaving the slope in 2020–22 (kg per meter of width)",
    )
    events = table("events.csv")
    bars(
        "events",
        [
            "2 largest floods\n16 days",
            "15 other events\n73 days",
            "Outside events\n2,375 days",
        ],
        [
            (
                key,
                c,
                [
                    float(one(events, event=j)[k])
                    for j in ["two_largest", "other_events", "outside"]
                ],
            )
            for key, c, k in [
                ("Suspended load estimate", INK, "observed_suspended_t"),
                ("WQbeta6 total", OLD, "BB_t"),
                ("Rust paired total", BLUE, "paired_t"),
            ]
        ],
        ",.0f",
        "Blackwood  /  Sediment during and between events (metric tons)",
        2.75,
    )
    fields = table("fields.csv")
    bars(
        "depth",
        ["Top two feet", "Next two feet", "Total to four feet"],
        [
            (
                key,
                c,
                [
                    float(
                        one(
                            fields,
                            site="wilke-season",
                            version=v,
                            period="2024-04-15",
                            quantity=q,
                        )["value"]
                    )
                    for q in [
                        "nitrate_0_to_2ft",
                        "nitrate_2_to_4ft",
                        "nitrate_to_1219.2mm",
                    ]
                ],
            )
            for key, c, v in [("WQbeta6", OLD, "beta"), ("Rust 1.0.0", BLUE, "rust")]
        ]
        + [("Soil test", INK, [25.8, 25.8, 51.6])],
        ".1f",
        "Wilke  /  Nitrate in the sampled soil, April 2024 (kg N/ha)",
        2.16,
    )
    history = table(WORK / "20261214_topanga/totals.csv")
    bars(
        "topanga",
        ["Undisturbed", "Burned"],
        [
            (
                key,
                c,
                [
                    float(
                        one(history, case=j, model=v, period="1980-2024")["volume_m3"]
                    )
                    / 1e6
                    for j in ["undisturbed", "burned"]
                ],
            )
            for key, c, v in [
                ("Development Forest", OLD, "forest"),
                ("Development Rust", BLUE, "rust"),
            ]
        ],
        ".2f",
        "Topanga  /  Water at the outlet over 45 years (million m³)",
        2.05,
    )


def road():
    case = "roads/mcminnville"
    water = one(table("water.csv"), case=case, ofe="3", quantity="runoff_mm")
    soil = one(table("element.csv"), case=case, ofe="3")
    assert int(water["days"]) == 5844 and int(soil["beta_rows"]) == 752
    f = plt.figure(figsize=(7, 2.7))
    for x, title, values in [
        (0.075, "Runoff (mm)", [float(water[k]) for k in ("beta", "rust")]),
        (
            0.585,
            "Sediment (kg/m)",
            [
                float(soil["beta_sum_kg_m"]),
                float(soil["rust_same_rows_kg_m"])
                + float(soil["rust_other_rows_kg_m"]),
            ],
        ),
    ]:
        ax = f.add_axes([x, 0.115, 0.395, 0.68])
        grid(ax)
        ax.set_title(title, fontsize=10, pad=13)
        columns = ax.bar(
            ["WQbeta6", "Rust 1.0.0"], values, color=[OLD, BLUE], width=0.63
        )
        ax.set_ylim(0, max(values) * 1.22)
        ax.bar_label(
            columns, labels=[f"{v:,.2f}" for v in values], padding=4, weight="bold"
        )
    save(f, "road")


def irrigation():
    rows = [r for r in table("focus.csv") if r["case"].endswith("furrow-depletion")]
    f = plt.figure(figsize=(7, 2.4))
    a = f.add_axes([0.068, 0.23, 0.916, 0.54])
    for key, c, style in [("beta", OLD, "o"), ("rust", BLUE, "s")]:
        pts = [
            (int(r["date"][-3:]), float(r[key + "_irrigation_mm"]))
            for r in rows
            if float(r[key + "_irrigation_mm"]) > 0
        ]
        assert len(pts) == 8
        x, y = np.array(pts).T
        a.vlines(x, 0, y, color=c, lw=1.2)
        a.scatter(
            x,
            y,
            marker=style,
            color=c if key == "beta" else "none",
            edgecolor=c,
            s=22 if key == "beta" else 68,
            lw=1.5,
            label="WQbeta6" if key == "beta" else "Rust 1.0.0",
        )
    a.axvspan(167, 172, facecolor=GOLD, alpha=0.36, zorder=-1)
    a.text(169.5, 51, "One day apart", ha="center", size=9, color=INK)
    grid(a)
    a.set_xlabel("Day of simulation year 1")
    a.set_ylim(0, 56)
    f.text(
        0.01,
        0.925,
        "LaCrosse  /  Depth of each furrow irrigation (mm)",
        size=10.4,
        weight="bold",
    )
    f.legend(
        loc="upper left",
        bbox_to_anchor=(0, 0.887),
        ncol=2,
        frameon=False,
        borderaxespad=0,
    )
    save(f, "farm")


def flows():
    for detail in [False, True]:
        f, axes = plt.subplots(1, 2, figsize=(7, 2.6))
        f.subplots_adjust(left=0.06, right=0.98, bottom=0.17, top=0.68, wspace=0.27)
        for i, (a, site) in enumerate(zip(axes, ["black", "cedar"], strict=True)):
            name = ["Blackwood", "Cedar"][i]
            if detail:
                sets = [
                    ("Gauge", INK, "BB", "observed_m3_s"),
                    ("Rust 1.0.0", BLUE, ["paired", "RR"][i], "mean_m3_s"),
                    ("WQbeta6", OLD, "BB", "mean_m3_s"),
                ]
                for label, c, k, key in sets:
                    daily = [
                        r
                        for r in table("floods.csv")
                        if r["site"] == site and r["run"] == k
                    ]
                    t = [date.fromisoformat(r["date"]) for r in daily]
                    y = [float(r[key]) for r in daily]
                    a.plot(
                        range(len(t)),
                        y,
                        "--" if c == OLD else "-",
                        lw=1.6,
                        color=c,
                        marker="D" if c == INK else None,
                        ms=2.6,
                        label=label,
                    )
                idx = np.linspace(0, len(t) - 1, 4).astype(int)
                a.set_xticks(idx, [t[x].strftime("%b %d") for x in idx])
                name += "  ·  " + str(t[0].year)
            else:
                obs = table(
                    WORK / "20261216_blackwood_cedar_110" / (site + "-plot.csv")
                )[:12]
                for label, c, k in [
                    ("Gauge", INK, "q"),
                    ("Rust 1.0.0", BLUE, "old-ref_q"),
                ]:
                    a.plot(
                        range(12),
                        [float(r[k]) for r in obs],
                        color=c,
                        lw=1.8,
                        marker="D" if c == INK else "o",
                        ms=3.3,
                        label=label,
                    )
                a.set_xticks(range(12), list("JFMAMJJASOND"))
            grid(a)
            a.set_title(name, loc="left", size=10.2, pad=6)
        f.text(
            0.008,
            0.93,
            (
                "Daily mean flow during two floods"
                if detail
                else "Mean flow by calendar month over the scoring dates"
            )
            + " (m³/s)",
            size=10.5,
            weight="bold",
        )
        h, l = axes[0].get_legend_handles_labels()
        f.legend(
            h,
            l,
            loc="upper left",
            bbox_to_anchor=(0, 0.9),
            ncol=3,
            frameon=False,
            borderaxespad=0,
        )
        save(f, "flood" if detail else "season")


def nitrate():
    f = plt.figure(figsize=(7, 2.15))
    a = f.add_axes([0.083, 0.18, 0.893, 0.60])
    rows = table("wilke_daily.csv")
    t = [date.fromisoformat(r["date"]) for r in rows]
    for label, c, key in [("WQbeta6", OLD, "beta"), ("Rust 1.0.0", BLUE, "rust")]:
        a.plot(
            t,
            [float(r[key + "_nitrate_kg_N_ha"]) for r in rows],
            color=c,
            label=label,
            lw=1.7,
            ls="--" if key == "beta" else "-",
        )
    grid(a)
    a.set_xticks(
        [
            date.fromisoformat(d)
            for d in [
                "2023-04-19",
                "2023-06-15",
                "2023-08-15",
                "2023-10-15",
                "2023-12-15",
                "2024-02-15",
                "2024-04-15",
            ]
        ],
        ["Apr 2023", "Jun", "Aug", "Oct", "Dec", "Feb", "Apr 2024"],
    )
    a.set_xlim(t[0], t[-1])
    h = date(2023, 8, 15)
    a.axvline(h, c=GREY, lw=1, ls=":")
    a.text(h, 121, "  Harvest", color=GREY)
    f.text(
        0.006,
        0.91,
        "Wilke  /  Daily nitrate in the full 1.8 m profile (kg N/ha)",
        size=10.4,
        weight="bold",
    )
    a.legend(loc="upper right", frameon=False, ncol=2, handlelength=2)
    save(f, "profile")


def bed():
    f, a = board(185)
    for x, w, base, c, head, val in [
        (0, 179, 83, SOFT, "Hillslope supply", "16,324.686 kg"),
        (253, 181, 83, "#F5EADB", "Sediment in transit", ""),
        (506, 194, 83, SOFT, "At the outlet", "6,442.894 kg"),
    ]:
        a.add_patch(Rectangle((x, base), w, 60, color=c))
        tag(a, x + w / 2, base + 37, head, INK, 9.6)
        tag(a, x + w / 2, base + 16, val, BLUE, 10)
    tag(a, 344, 167, "Fresh erosion adds 2.869 kg", OLD)
    arrow(a, (344, 157), (344, 134), OLD)
    arrow(a, (183, 112), (249, 112))
    arrow(a, (437, 112), (502, 112))
    arrow(a, (292, 92), (292, 38), OLD)
    arrow(a, (398, 38), (398, 92), GREEN)
    tag(a, 277, 59, "9,903.052 kg settled", OLD, 9.5, "right")
    tag(a, 413, 59, "18.391 kg moved again", GREEN, 9.5, "left")
    a.add_patch(Rectangle((119, 1), 456, 32, color="#E8D0B2"))
    tag(a, 347, 17, "Loose sediment left on the bed   ·   9,884.661 kg")
    save(f, "bed")


def split(name, lines, total, subtitle):
    f, a = board(115)
    tag(a, 0, 99, subtitle, INK, 10, "left")
    x = 0
    for key, num, col in lines:
        w = 700 * num / total
        a.add_patch(Rectangle((x, 50), w - 2, 29, color=col))
        tag(a, x + (w - 2) / 2, 64.5, f"{num:,}", "white", 10)
        tag(a, x + (w - 2) / 2, 26, key, col, 9.3)
        x += w
    assert abs(x - 700) < 1e-6
    save(f, name)


def units():
    f, a = board(151)
    a.add_patch(Polygon([(8, 41), (75, 123), (223, 123), (155, 41)], color="#C5DBB3"))
    for k in range(8):
        a.plot([18 + k * 18, 85 + k * 18], [42, 122], color="#91B583", lw=1.1)
    a.plot([9, 155], [32, 32], c=GREEN)
    tag(a, 81, 15, "100 m", GREEN)
    tag(a, 107, 84, "1 hectare", INK)
    tag(a, 117, 140, "1 mm of runoff", BLUE)
    arrow(a, (227, 84), (276, 84))
    tag(a, 341, 83, "10 m³", BLUE, 18)
    arrow(a, (396, 84), (454, 112))
    arrow(a, (396, 84), (454, 50))
    tag(a, 471, 114, "In 10 minutes", INK, 10, "left")
    tag(a, 471, 92, "16.67 liters per second", BLUE, 10, "left")
    tag(a, 471, 51, "In one hour", INK, 10, "left")
    tag(a, 471, 29, "2.78 liters per second", BLUE, 10, "left")
    save(f, "units")


def spans():
    f, a = board(139)
    for i, (site, cut, end) in enumerate(
        [("Blackwood", 1986, 1992.745), ("Cedar", 1995, 2003.745)]
    ):
        y = 86 - 47 * i
        tag(a, 0, y, site, INK, 10, "left")
        for start, stop, c, k in [
            (1980, 1982, GREY, "Start"),
            (1982, cut, OLD, "Fit"),
            (cut, end, BLUE, "Score"),
        ]:
            x = 134 + 23 * (start - 1980)
            w = (stop - start) * 23
            a.add_patch(Rectangle((x, y - 15), w - 1, 30, color=c))
            tag(a, x + w / 2, y, k, "white", 8.6)
    for year in [1980, 1982, 1986, 1990, 1995, 2000, 2003]:
        tag(a, 134 + 23 * (year - 1980), 120, str(year), GREY, 8.8)
    save(f, "spans")


if __name__ == "__main__":
    parity()
    storm()
    road()
    numeric()
    irrigation()
    bed()
    flows()
    nitrate()
    units()
    spans()
    path(
        "scope",
        ["Weather", "Hillslope", "Stream", "Outlet"],
        [
            "Storms, soil and\nland management",
            "Runoff, erosion and\ncrop growth",
            "Flow, deposition\nand bed erosion",
            "Water volume, peak\nand sediment yield",
        ],
    )
    path(
        "method",
        ["Translate", "Replay", "Trace", "Check"],
        [
            "Follow the Forest\ncalculation order",
            "Run the same inputs\nfrom the first day",
            "Find where the daily\nhistories diverge",
            "Test the physics and\ncompare with data",
        ],
    )
    path(
        "wq",
        ["Inputs", "Soil and residue", "Plant", "After harvest"],
        [
            "Rain, fertilizer\nand amendments",
            "Release, storage\nand losses",
            "Uptake into shoots,\nroots and grain",
            "Grain removed,\nresidue returned",
        ],
    )
    path(
        "migration",
        ["Keep originals", "Convert", "Regenerate", "Compare"],
        [
            "Inputs, options\nand earlier results",
            "One TOML control\nper role and run",
            "Hillslope passes,\nthen the network",
            "Daily and seasonal\noutputs by location",
        ],
    )
    path(
        "review",
        ["Hillslopes", "Reaches", "Watersheds", "Measurements"],
        [
            "One process and\ncomplete seasons",
            "Identical inflow to\neach channel model",
            "Each program makes\nits own inputs",
            "Compare with gauges,\nharvests and soil tests",
        ],
    )
    path(
        "versions",
        ["1995", "Dec 10, 2026", "Build 261215", "Dec 17, 2026"],
        [
            "Documented USDA\nWEPP release",
            "Forest WQbeta6\nreport",
            "Rust 1.0.0\nsource and builds",
            "Retrospective\ncomparison",
        ],
    )
    path(
        "checks",
        ["One hillside", "One channel", "Three platforms", "Two histories"],
        [
            "1,095 daily records\nincluding dry days",
            "365 daily records\n52,560 intervals",
            "Linux, Windows,\nApple Silicon",
            "All compared daily\nfields agree",
        ],
    )
    path(
        "scale",
        ["Source tree", "Native build", "Hillslope", "Watershed"],
        [
            "122577e and the\nlocked dependencies",
            "Use the matching\nprogram pair",
            "Create H1.hbp and\nsix hillside tables",
            "Read H1.hbp and\ncheck bed storage",
        ],
    )
    path(
        "reach",
        ["Time", "Distance", "Material", "Result"],
        [
            "Hourly supply,\n10-minute routing",
            "Connected reaches\nin downstream order",
            "Five sediment sizes\nand two origins",
            "Bed stock and\noutlet export",
        ],
    )
    split(
        "history",
        [("Through WQbeta6", 98, GREEN), ("After WQbeta6", 136, BLUE)],
        234,
        "Forest history   /   234 patches containing a repair",
    )
    split(
        "limits",
        [("Both programs finished", 187, BLUE), ("", 8, OLD)],
        195,
        "195 comparisons   /   Complete histories available in both programs",
    )

    # Group counts are read from the same records used for the appendices.
    for name, data, field, groups in [
        (
            "register",
            BASE / "change-register.csv",
            "implementation_status",
            [
                ("shipped", "Released", GREEN),
                ("optional", "Optional", BLUE),
                ("evidence", "Evaluation", INK),
                ("library-only", "Library", OLD),
                ("deferred", "Deferred", GREY),
            ],
        ),
        (
            "operations",
            BASE / "planning/pre-draft/components.csv",
            "disposition",
            [
                ("retained", "Retained", GREEN),
                ("different", "Different handling", BLUE),
                ("outside", "Outside scope", GREY),
                ("tested-difference", "Tested difference", OLD),
            ],
        ),
    ]:
        records = table(data)
        f, a = board(105)
        span = 700 / len(groups)
        for i, (value, label, c) in enumerate(groups):
            n = sum(r[field] == value for r in records)
            x = (i + 0.5) * span
            tag(a, x, 87, f"{label}  ·  {n}", c, 9)
            for j in range(n):
                a.add_patch(
                    Circle((x - 56 + (j % 15) * 8, 58 - 16 * (j // 15)), 3.65, color=c)
                )
        save(f, name)
