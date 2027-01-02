"""Standalone rectangular decision report. Run with the project Python."""

import base64
import csv
import io
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
study = here.parent
base = "straight-equal-RBF-C6"
totals = pd.read_csv(here / "totals.csv").set_index(["case", "schedule"])
hours = pd.read_csv(here / "hourly.csv")
hours = hours[hours.case == base].set_index(["schedule", "hour", "section"])
bins = pd.read_csv(here / "intervals.csv")
bw = pd.read_csv(here / "blackwood.csv")
cost = pd.read_csv(here / "benchmark.csv")
export = io.StringIO()
writer = csv.writer(export)
writer.writerow(["Table", "Row", "Quantity", "Value"])


def table(title, heads, rows):
    body = ""
    for name, *values in rows:
        body += f'<tr><th scope="row">{name}</th>'
        for col, v in zip(heads[1:], values, strict=True):
            if isinstance(v, str):
                text = v
            else:
                text = f"{float(v):z,.2f}"
            writer.writerow([title, name, col, v])
            body += f"<td>{text}</td>"
        body += "</tr>"
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    return f'<div tabindex="0" role="region" aria-label="{title}" class="scroller"><table><caption>{title}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def plot():
    title = "Cumulative infiltration since 09:00 at 200–250 m · 7 January"
    series = []
    for key in ("hour", "storm10"):
        series.append(
            bins[(bins.section == 5) & (bins.hour == 9) & (bins.schedule == key)]
            .entry_m3.cumsum()
            .to_list()
        )
    svg = ""
    for n in range(0, 601, 150):
        y = 231 - n * 0.32
        svg += f'<path stroke="#b5c8ca" d="M52 {y}H416"/><text x="45" y="{y + 5}" text-anchor="end">{n}</text>'
    for j, txt in enumerate(["09:00", "09:20", "09:40", "10:00"]):
        svg += f'<text x="{52 + j * 120}" y="255" text-anchor="middle">{txt}</text>'
    for (col, dash), values in zip([("#ab4606", ""), ("#006755", "8 4")], series):
        points = " ".join(
            f"{52 + i * 60},{231 - v * 0.32:.3f}" for i, v in enumerate([0] + values)
        )
        svg += f'<polyline points="{points}" stroke="{col}" stroke-dasharray="{dash}" stroke-width="3" fill="none"/>'
        for i, v in enumerate(values, 1):
            x, y = 52 + i * 60, 231 - v * 0.32
            svg += (
                f'<circle cx="{x}" cy="{y}" r="4" fill="{col}"/>'
                if dash
                else f'<rect x="{x - 4}" y="{y - 4}" width="8" height="8" fill="{col}"/>'
            )
    svg += '<text x="52" y="22">Cumulative infiltration (m³)</text><text x="405" y="43" text-anchor="end" fill="#006755">10 min</text><text x="405" y="173" text-anchor="end" fill="#ab4606">Hourly</text>'
    rows = [
        [f"09:{10 * j:02d}" if j < 6 else "10:00", a, b]
        for j, (a, b) in enumerate(zip(*series), 1)
    ]
    return (
        f'<div class="pair"><figure><figcaption>{title}</figcaption><svg viewBox="0 0 450 272" role="img" aria-label="{title}">{svg}</svg></figure>'
        + table(title, ["Time", "Hourly (m³)", "10 min (m³)"], rows)
        + "</div>"
    )


def at(names, keys):
    return [[label, *[totals.loc[(base, k), f] for f in keys]] for k, label in names]


def peak():
    r = []
    for mode, label in [("hour", "Hourly"), ("storm10", "10 min")]:
        for i in [5, 6]:
            d = hours.loc[mode, 9, i]
            r.append(
                [
                    label + " · " + ("200–250 m" if i == 5 else "250–300 m"),
                    d.inflow_m3,
                    d.rain_m3,
                    d.entry_m3,
                    d.surface_gain_m3,
                    d.direct_m3,
                ]
            )
    return table(
        "Water in each forest section · 09:00–10:00 (m³)",
        [
            "Exchange and section",
            "Runoff in",
            "Rain at ground",
            "Infiltration",
            "Surface storage gain",
            "Runoff out",
        ],
        r,
    )


def effects():
    rows = []
    for mode, label in [("peak10", "Peak only"), ("peakFollow", "Peak and next hour")]:
        h = hours.loc[mode, 10, 6]
        rows.append(
            [
                label,
                h.inflow_m3,
                h.rain_m3,
                -h.surface_gain_m3,
                h.entry_m3,
                h.direct_m3,
                h.load_out_kg,
            ]
        )
    return table(
        "Final 50 m · 10:00–11:00",
        [
            "10 min exchanges",
            "Runoff in (m³)",
            "Rain (m³)",
            "Surface storage used (m³)",
            "Infiltration (m³)",
            "Runoff out (m³)",
            "Load out (kg)",
        ],
        rows,
    )


def rectangles():
    order = []
    for g, label in [
        ("straight", "Uniform"),
        ("concave", "Concave"),
        ("convex", "Convex"),
    ]:
        for cover in ["RBF", "RBB"]:
            for storm in [6, 4]:
                name = (
                    label
                    + " · "
                    + ("forest" if cover == "RBF" else "burn")
                    + " · "
                    + ("100" if storm == 6 else "60")
                    + " mm"
                )
                order.append((f"{g}-equal-{cover}-C{storm}", name))
    blocks = []
    for f, title in [
        ("outlet_m3", "Surface runoff (m³)"),
        ("outlet_kg", "Sediment delivery (kg)"),
        ("loss_kg", "Whole-hill deposition (kg)"),
    ]:
        rows = [
            [
                n,
                *[
                    totals.loc[(c, k), f]
                    for k in ["hour", "adaptive", "ten", "five", "one", "half"]
                ],
            ]
            for c, n in order
        ]
        blocks.append(
            "<details><summary>"
            + title
            + " for all 12 cases</summary>"
            + table(
                title + " · 7–13 January",
                [
                    "Grade, lower cover and rain",
                    "Hourly",
                    "Adaptive",
                    "Fixed 10 min",
                    "5 min",
                    "1 min",
                    "30 s",
                ],
                rows,
            )
            + "</details>"
        )
    return "".join(blocks)


def scores():
    daily = []
    water = []
    for hill, frame in list(bw[bw.reference == "fine"].groupby("hill")) + [
        ("All five", bw[bw.reference == "fine"])
    ]:
        for mode, name in [
            ("hour", "Hourly"),
            ("adaptive", "Adaptive"),
            ("ten", "Fixed 10 min"),
        ]:
            if mode == "ten" and hill != "All five":
                continue
            d = frame[frame.schedule == mode].sum(numeric_only=True)
            k = f"{hill} · {name}"
            daily.append(
                [
                    k,
                    100 * d.matched_kg / d.ref_dep_kg,
                    100 * d.excess_kg / d.ref_dep_kg,
                    100 * d.out_abs_kg / d.ref_out_kg,
                ]
            )
            water.append(
                [
                    k,
                    100 * d.daily_water_abs_m3 / d.ref_surface_m3,
                    100 * d.hourly_water_abs_m3 / d.ref_surface_m3,
                    100 * d.peak_abs_m3_s / d.ref_peak_sum_m3_s,
                    f"{int(d.annual_shifts)} of {int(d.years)}",
                ]
            )
    return table(
        "Daily sediment · 1980–2025",
        ["Rectangle and exchange", "Captured (%)", "Excess (%)", "Delivery gap (%)"],
        daily,
    ), table(
        "Water and peak timing · 1980–2025",
        [
            "Rectangle and exchange",
            "Daily gap (%)",
            "Hourly gap (%)",
            "Daily peak gap (%)",
            "Annual peak hour differs",
        ],
        water,
    )


def resources():
    rows = []
    for name, label in [
        ("hour", "Hourly"),
        ("adaptive", "Adaptive"),
        ("ten", "Fixed 10 min"),
    ]:
        r = cost[cost.schedule == name]
        assert len(r) == 20 and r.matched.all()
        rows.append([label, r.wall_s.sum() / 4, r.cpu_s.sum() / 4, r.max_mib.max()])
    return (
        table(
            "Five complete histories · mean of four runs per schedule",
            ["Exchange", "Wall (s)", "CPU (s)", "Peak memory (MiB)"],
            rows,
        ),
        f"{100 * (rows[1][2] / rows[0][2] - 1):.1f}",
        f"{100 * (rows[2][2] / rows[0][2] - 1):.1f}",
    )


daily, water = scores()
timing, cpu, fixed = resources()
outputs = ["outlet_m3", "loss_kg", "outlet_kg"]
labels = ["Soil exchange", "Surface out (m³)", "Deposition (kg)", "Delivery (kg)"]
events = pd.read_csv(here / "exceptions.csv")
switch = table(
    "Surface outflow on 581 · 6 June 1996 (m³)",
    ["Hour", "Adaptive rule", "Hourly", "Adaptive", "Fixed 10 min", "30 s"],
    [
        [
            f"{r.hour}–{r.hour + 1}",
            "10 min" if r.ten_min_exchange else "Hourly",
            r.hour_m3,
            r.adaptive_m3,
            r.ten_m3,
            r.fine_m3,
        ]
        for r in events[events.hill == 581].itertuples()
    ],
)
content = {
    "SWITCH": switch,
    "STYLE": (here.parents[3] / "tools/pages/theme.css").read_text()
    + (study / "i1/style.css").read_text(),
    "OPEN": table(
        "Uniform rectangle with lower forest · 7–13 January",
        labels,
        at(
            [("hour", "Hourly"), ("adaptive", "Adaptive"), ("ten", "Fixed 10 min")],
            outputs,
        ),
    ),
    "PLOT": plot(),
    "PEAK": peak(),
    "LADDER": table(
        "Same 10 min surface steps and 12 internal soil steps per hour",
        labels,
        at(
            [
                ("hour12", "60 min"),
                ("storm30", "30 min"),
                ("storm20", "20 min"),
                ("storm10", "10 min"),
            ],
            outputs,
        ),
    ),
    "TIMES": table(
        "Changing only selected hours · 7–13 January",
        ["10 min exchange window", *labels[1:]],
        at(
            [
                ("hour", "Never"),
                ("history10", "Before rain only"),
                ("peak10", "09:00–10:00"),
                ("peakFollow", "09:00–11:00"),
                ("storm10", "06:00–24:00"),
            ],
            outputs,
        ),
    ),
    "AFTER": effects(),
    "FINE": table(
        "One-minute surface and internal soil steps during the storm",
        labels,
        at(
            [
                ("hourFine", "60 min"),
                ("tenFine", "10 min"),
                ("fiveFine", "5 min"),
                ("twoFine", "2 min"),
                ("one", "1 min"),
            ],
            outputs,
        ),
    ),
    "RECTANGLES": rectangles(),
    "DAILY": daily,
    "WATER": water,
    "COST": timing,
    "CPU": cpu,
    "FIXED": fixed,
}
content["CSV"] = base64.b64encode(export.getvalue().encode()).decode()
html = (here / "report.in").read_text()
for name, value in content.items():
    html = html.replace("@" + name + "@", value)
Path(sys.argv[1]).write_text(html)
