"""Make the private review figures from the matched histories and field references."""

import csv
import datetime as dt
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D

root = Path(__file__).resolve().parent
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#CCD8DA",
        "xtick.color": "#405661",
        "ytick.color": "#405661",
        "axes.labelcolor": "#405661",
        "text.color": "#183445",
    }
)
ink = "#183445"
orange = "#AC4718"
blue = "#006C81"
muted = "#425C64"
light = "#DFEBEC"
gold = "#F9DE99"
versions = ["beta", "rust"]
colors = [orange, blue]


def table(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def select(rows, **filters):
    (only,) = [r for r in rows if all(r[k] == v for k, v in filters.items())]
    return only


def pair(rows, k, **filters):
    rec = select(rows, **filters)
    return [float(rec[v + k]) for v in versions]


def fields(site, q, t):
    return [
        float(
            select(data["fields"], site=site, version=v, quantity=q, period=t)["value"]
        )
        for v in versions
    ]


def text(x, y, s, size=11, c=ink, bold=False, align="left"):
    fig.text(
        x,
        y,
        s,
        fontsize=size,
        color=c,
        weight="bold" if bold else "normal",
        va="top",
        ha=align,
        linespacing=1.43,
    )


def page(n, topic, title, deck, key=None):
    global fig
    fig = plt.figure(figsize=(8.5, 11))
    text(
        0.075,
        0.954,
        "WEPP–FOREST    /    1.0.0     +     EVIDENCE FOR REVIEW",
        9,
        blue,
        True,
    )
    text(0.925, 0.954, f"{n:02d}    /    {topic.upper()}", 9, muted, True, "right")
    fig.add_artist(Line2D([0.075, 0.925], [0.927, 0.927], lw=1.2, color=light))
    text(0.075, 0.904, title, 20, ink, True)
    text(0.075, 0.85, deck, 11, muted)
    for i, (col, label) in enumerate(
        [(orange, "WQbeta6 rev. 2"), (blue, "Rust 1.0.0")]
        + ([(ink, key)] if key else [])
    ):
        x = [0.075, 0.35, 0.575][i]
        fig.add_artist(
            Line2D(
                [x, x + 0.027],
                [0.778, 0.778],
                lw=3 if i < 2 else 1.6,
                color=col,
                marker="D" if i == 2 and key == "Gauge" else None,
                ms=3,
            )
        )
        text(x + 0.039, 0.786, label, 9.5, col, True)


def panel(y, heading, lower=0.23, left=0.137, width=0.76):
    text(0.075, y, heading, 12, ink, True)
    ax = fig.add_axes([left, y - lower, width, lower - 0.05])
    ax.tick_params(length=0, pad=6, labelsize=9)
    ax.grid(axis="y", color=light, linewidth=0.8)
    ax.set_axisbelow(True)
    return ax


def bars(ax, rows, labels, decimals=1, reference=None, limit=None):
    x = np.arange(len(rows))
    numbers = np.array(rows)
    palette = colors
    if reference:
        numbers = np.column_stack((numbers, reference))
        palette = [*colors, ink]
    width = 0.64 / len(palette) if not reference else 0.27
    for i, col in enumerate(palette):
        b = ax.bar(
            x + (i - (len(palette) - 1) / 2) * width,
            numbers[:, i],
            width - 0.025,
            color=col,
        )
        ax.bar_label(
            b, fmt=f"%.{decimals}f", color=col, fontsize=9, padding=3, fontweight="bold"
        )
    ax.set_xticks(x, labels)
    ax.set_ylim(0, limit or numbers.max() * 1.3)
    ax.set_xlim(-0.55, len(x) - 0.45)


def finish(pdf, point, foot):
    fig.add_artist(Line2D([0.075, 0.925], [0.176, 0.176], lw=1.3, color=blue))
    text(0.075, 0.157, point, 11, ink, True)
    text(0.075, 0.091, foot, 8.8, muted)
    text(
        0.075,
        0.038,
        "WORKING MATERIAL    /    261210 WQbeta6 revision 2  →  261215 Rust 1.0.0    /    Linux x86-64",
        8,
        blue,
        True,
    )
    pdf.savefig(fig)
    plt.close(fig)


def controls(pdf):
    page(
        1,
        "scope",
        "Two checks with a known answer",
        "We replayed 195 hillside cases. Both programs finished 187, covering 485,379 days\nacross slope sections. Two simple tests let us check the amount present at the start.",
    )
    ax = panel(0.729, "McCall   /   Water held in new snow on the first day, mm", 0.207)
    bars(
        ax,
        [
            pair(data["water"], "_first", case="snow/" + d, quantity="snow_water_mm")
            for d in ["50", "100", "200"]
        ],
        ["Light  ·  50 kg/m³", "100 kg/m³", "Dense  ·  200 kg/m³"],
        2,
    )
    text(
        0.075,
        0.468,
        "A cold day brought 5.90 mm of water as snow. Changing its density should change\nthe depth of the snow, while leaving the amount of water the same.",
        10.3,
        muted,
    )
    ax = panel(
        0.391,
        "Grand Lake   /   Pesticide present before the first application, kg/ha",
        0.157,
    )
    values = pair(
        data["chemistry"],
        "",
        case="wq/control",
        species="3",
        quantity="opening",
        ofe="1",
    )
    ax.barh([1, 0], values, height=0.58, color=colors)
    ax.set_yticks([1, 0], ["Beta", "Rust"])
    ax.grid(False)
    ax.axvline(4, lw=1.1, ls="--", color=ink)
    ax.set_ylim(-0.5, 1.65)
    ax.set_xlim(0, 8.2)
    for i, v in enumerate(values):
        ax.text(
            v + 0.1,
            1 - i,
            f"{v:.2f}",
            ha="left",
            va="center",
            color=colors[i],
            weight="bold",
        )
    finish(
        pdf,
        "The input specifies 1 kg/ha on leaves and 1 in each of three soil layers.\nRust starts at 4 kg/ha. The beta treats the soil mass as a concentration.",
        "Ledger 066 and 109  ·  water.csv and chemistry.csv. Runs include sensitivity tests with shared inputs.\nSix other cases finished only in Rust. Two stopped in both programs. All eight remain in panel.csv.",
    )


def decisions(pdf):
    page(
        2,
        "water",
        "Where did the water go?",
        "Buried drains carry water away before it can seep deeper. At Hoytville, changing how\neasily water crosses the bottom of the soil profile had a large effect in Rust.",
    )
    cases = ["variant/bed-low", "tile/hourly", "variant/bed-high"]
    ax = panel(0.729, "Five years of tile drainage, mm   /   Hourly calculation", 0.197)
    bars(
        ax,
        [pair(data["water"], "", case=c, quantity="tile_mm") for c in cases],
        ["Slow  ·  0.001 mm/h", "Original  ·  0.01 mm/h", "Fast  ·  10 mm/h"],
        2,
    )
    text(
        0.075,
        0.479,
        "As the bottom became more permeable, deep seepage in Rust rose from 69 to 830 mm.\nThe beta reported 881 mm at all three settings. Both versions responded in daily mode.",
        10.2,
        muted,
    )
    ax = panel(
        0.397, "LaCrosse, Washington   /   Year 1, day 169 of the furrow test", 0.16
    )
    for i, v in enumerate(versions):
        series = [
            (100 * float(r["threshold"]), float(r["day169_mm"]))
            for r in data["threshold"]
            if r["version"] == v
        ]
        last = max(t for t, m in series if m)
        ax.plot([28, last], [1 - i] * 2, lw=8, c=colors[i], solid_capstyle="butt")
        ax.text(
            last - 0.105 if i else last - 0.045,
            1 - i + 0.16,
            f"{last:.2f}%",
            color=colors[i],
            weight="bold",
            ha="right",
        )
    ax.axvline(30, c=ink, ls="--", lw=1.25)
    ax.text(29.94, 1, "Original trigger", va="center", ha="right", size=9)
    ax.set_xlim(28, 30.52)
    ax.set_ylim(-0.44, 1.61)
    ax.set_xticks(
        [28, 28.5, 29, 29.5, 30, 30.5], ["28%", "28.5%", "29%", "29.5%", "30%", "30.5%"]
    )
    ax.set_yticks([1, 0], ["Beta", "Rust"])
    finish(
        pdf,
        "The bars end at the highest soil depletion setting that triggered watering.\nAt 30%, Rust applied 40.16 mm on day 169. The beta applied 41.00 on day 170.",
        "Ledger 069  ·  water.csv, threshold.csv and focus.csv. The lower chart enlarges the 28–30.5% range.\nAll 551 settings per program had identical prior days within each version. These are model tests.",
    )


def gauges(pdf):
    page(
        3,
        "streamflow",
        "Both versions underestimated flood flows",
        "The two models often overlap. Both came within 6% of the multi-year gauge totals\nincluding estimated days. Without those days, Rust was 7.2% low at Blackwood.",
        "Gauge",
    )
    for i, (site, layout, caption) in enumerate(
        [
            ("black", "paired", "Blackwood Creek   /   February–March 1986"),
            ("cedar", "RR", "Cedar Creek   /   November 1999"),
        ]
    ):
        ax = panel(0.729 - i * 0.286, caption + "   ·   m³/s", 0.209)
        for j, code in enumerate(["BB", layout]):
            selected = [
                r for r in data["floods"] if r["site"] == site and r["run"] == code
            ]
            x = [dt.date.fromisoformat(r["date"]) for r in selected]
            if j == 0:
                ax.plot(
                    x,
                    [float(r["observed_m3_s"]) for r in selected],
                    color=ink,
                    lw=1.5,
                    marker="D",
                    ms=3,
                )
            ax.plot(
                x,
                [float(r["mean_m3_s"]) for r in selected],
                lw=2,
                ls="--" if j == 1 else "-",
                c=colors[j],
                marker="o" if j else None,
                ms=3,
            )
        ax.set_ylim(bottom=0)
        ticks = x[:: 7 if not i else 3] + [x[-1]]
        ax.set_xticks(ticks, [t.strftime("%b %d") for t in ticks])
        ax.margins(x=0.025)
    finish(
        pdf,
        "On March 8, Blackwood averaged 26.1 m³/s against 3.9 and 3.6 simulated.\nOn November 25, Cedar averaged 42.8 m³/s against 28.5 and 28.1 simulated.",
        "floods.csv and gauge.csv  ·  Previously fitted inputs. Blackwood uses 15% more precipitation and paired\nRust passes. Cedar uses a −2 °C rain–snow threshold and the Forest layout. Flows are daily means.",
    )


def soil(pdf):
    page(
        4,
        "sediment",
        "Soil loss can change in either direction",
        "In two loam examples, Rust produced more runoff and carried less soil off the slope.\nWith the severe-fire settings for clay loam, Rust carried more soil.",
        "Suspended load  ·  gauge",
    )
    ax = panel(
        0.729,
        "Grand Lake   /   Sediment leaving the slope, kg per meter of width",
        0.198,
    )
    names = ["forest-loam", "high-sev-fire-loam", "high-sev-fire-clay-loam"]
    recs = [select(data["element"], case="forest2006/" + n) for n in names]
    bars(
        ax,
        [[float(r["beta_sum_kg_m"]), float(r["rust_same_rows_kg_m"])] for r in recs],
        ["Forest  ·  loam", "Severe fire  ·  loam", "Severe fire  ·  clay loam"],
        2,
    )
    text(
        0.075,
        0.475,
        "We varied the soil settings for forest and fire, keeping weather, slope and vegetation\nmanagement fixed. Totals cover 2020–22. No field measurements enter this test.",
        10.2,
        muted,
    )
    ax = panel(
        0.397,
        "Blackwood   /   Total modeled export and suspended load, metric tons",
        0.163,
    )
    groups = [
        select(data["events"], event=k)
        for k in ["two_largest", "other_events", "outside"]
    ]
    bars(
        ax,
        [[float(r["BB_t"]), float(r["paired_t"])] for r in groups],
        ["Two biggest floods", "Other 15 events", "Outside events"],
        0,
        [float(r["observed_suspended_t"]) for r in groups],
        8800,
    )
    finish(
        pdf,
        "Two floods accounted for 70% of the suspended load at the gauge. Both\nmodels put most of their total export outside the 17 event windows.",
        "element.csv and events.csv  ·  Blackwood, Jan 1986–Sep 1992. The gauge estimates suspended soil.\nThe models also include coarser material. Rust used paired hourly inputs and fitted channel settings.",
    )


def washington(pdf):
    page(
        5,
        "field comparison",
        "A close wheat yield hid a nitrate gap",
        "At Wilke, Washington, wheat yielded 38.7 bushels per acre. The beta predicted 38.46\nand Rust 39.05. The following April, a soil test told a different story.",
        "Measured",
    )
    ax = panel(
        0.729,
        "Wilke   /   Nitrate left in the soil in April 2024, kg of nitrogen per hectare",
        0.199,
    )
    refs = [r for r in table("references.csv") if r["basis"] == "soil test"]
    bars(
        ax,
        [fields(r["site"], r["quantity"], r["period"]) for r in refs],
        ["Upper 4 ft in total", "First 2 ft", "Next 2 ft"],
        1,
        [float(r["low"]) for r in refs],
        67,
    )
    text(
        0.075,
        0.478,
        "The field test found 25.8 kg/ha in each half. The beta came close to the total but put\ntoo much near the surface. Rust fell short, especially in the deeper half.",
        10.2,
        muted,
    )
    ax = panel(
        0.395,
        "When did the gap develop?   /   Modeled nitrate in the full 1.8 m, kg N/ha",
        0.16,
    )
    daily = data["wilke_daily"]
    dates = [dt.date.fromisoformat(r["date"]) for r in daily]
    for i, ver in enumerate(versions):
        ax.plot(
            dates,
            [float(r[ver + "_nitrate_kg_N_ha"]) for r in daily],
            color=colors[i],
            lw=1.9,
            ls="--" if i else "-",
        )
    harvest = dt.date(2023, 8, 15)
    ax.axvline(harvest, ls=":", lw=1, color=muted)
    ax.set_ylim(0, 170)
    ax.set_yticks([0, 50, 100, 150])
    ax.set_xlim(dates[0], dates[-1])
    ax.set_xticks(
        [dates[0], harvest, dt.date(2023, 11, 15), dates[-1]],
        ["Apr 19, 2023", "Aug 15", "Nov 15", "Apr 15, 2024"],
    )
    ax.text(
        harvest,
        144,
        "  Harvest",
        ha="left",
        va="top",
        color=ink,
        fontsize=9,
        weight="bold",
    )
    finish(
        pdf,
        "At harvest, the full soil profile differed by 0.84 kg N/ha. A month later,\nthe gap reached 12.44 kg N/ha. By April it was 19.35 kg N/ha.",
        "fields.csv and wilke_daily.csv  ·  The upper chart uses the sampled depth. The lower one includes deeper\nsoil and shows all 363 daily values. Both versions peaked near 146 kg N/ha after spring fertilization.",
    )


def transfer(pdf):
    page(
        6,
        "cropping systems",
        "Do the soil results carry over?",
        "At Pullman we ran the same 30-year wheat and pea rotation with two sets of fertilizer,\ncrop growth and nitrogen settings. Both gave much lower soil nitrate in Rust.",
    )
    ax = panel(0.729, "Pullman   /   Median March nitrate to 1.5 m, kg N/ha", 0.201)
    ref = select(table("references.csv"), site="pullman")
    ax.axhspan(float(ref["low"]), float(ref["high"]), color=gold, zorder=0)
    bars(
        ax,
        [
            fields("pullman-" + name, "median_nitrate_to_1500mm", "March")
            for name in ("stock", "soiln")
        ],
        ["Stock scenario", "Linear SoilN scenario"],
        1,
        limit=160,
    )
    ax.text(
        0.5, 134, "Regional range    105–150", ha="center", weight="bold", fontsize=9.5
    )
    text(
        0.075,
        0.479,
        "Each bar shows the middle of five March 15 values from the later years of the rotation.\nThe shaded range comes from nearby studies on other fields.",
        10.2,
        muted,
    )
    ax = panel(0.395, "Indian Head, 2017   /   Modeled nitrate to 1 m, kg N/ha", 0.16)
    bars(
        ax,
        [
            fields("indian", "nitrate_to_1000mm", t)
            for t in ("2017-05-05", "2017-08-29", "2017-12-31")
        ],
        ["May 5", "Harvest  ·  Aug 29", "Dec 31"],
        1,
    )
    finish(
        pdf,
        "Both versions removed about 38 kg N/ha in grain at Indian Head. Check\nsoil nitrogen separately before reusing the earlier crop settings.",
        "fields.csv and references.csv  ·  The regional range and Wilke measurements come from the Washington\nexamples in the WQbeta6 report. The Indian Head results refer to this specific test input.",
    )


if __name__ == "__main__":
    data = {p.stem: table(p) for p in (root / "data").glob("*.csv")}
    with PdfPages(
        root / "evidence.pdf",
        metadata={
            "Title": "WEPP-Forest 1.0.0 | Evidence for review",
            "CreationDate": None,
            "ModDate": None,
        },
    ) as report:
        for draw in (controls, decisions, gauges, soil, washington, transfer):
            draw(report)
