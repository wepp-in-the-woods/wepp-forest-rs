"""Render the static worked example and package the offline comparison tool."""

import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
data = Path(sys.argv[1]).read_text()
cases = json.loads(data)
colors = ["#ab4606", "#006755"]
names = ["Rectangle", "Narrowing"]
widths = [[100] * 6, [150, 130, 110, 90, 70, 50]]
default = [cases["production/straight-" + w + "-BBB-C2"] for w in ("equal", "inward")]
empty = [0] * 7 + [None] * 5 + [[]]


def row(k, i, hour=6):
    return default[k]["rows"].get(str(6 * hour + i), empty)


def table(title, cols, rows):
    head = "".join(f'<th scope="col">{c}</th>' for c in cols)
    body = ""
    for name, *vals in rows:
        body += f'<tr><th scope="row">{name}</th>'
        for v in vals:
            s = f"{v:,.2f}" if isinstance(v, float) else v
            body += f"<td>{s}</td>"
        body += "</tr>"
    return f'<div class="scroller" role="region" aria-label="{title}" tabindex="0"><table><caption>{title}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def figure(title, svg):
    return f'<figure><figcaption>{title}</figcaption><svg viewBox="0 0 410 240" role="img" aria-label="{title}">{svg}</svg></figure>'


def label(x, y, s, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{s}</text>'


def plan(k):
    c = colors[k]
    svg = (
        label(20, 22, "Divide", "start")
        + label(390, 22, "Outlet", "end")
        + label(205, 22, "Flow →")
    )
    for i, w in enumerate(widths[k]):
        x = 25 + i * 60
        svg += f'<rect x="{x}" y="{83 - w * 0.34}" width="60" height="{w * 0.68}" fill="{c}" fill-opacity=".12" stroke="{c}"/>'
        svg += label(x + 30, 88, str(w))
    svg += label(25, 160, "90 m", "start") + label(385, 202, "0 m", "end")
    svg += (
        f'<path d="M25 166 L385 207 H25Z" stroke="{c}" fill="{c}" fill-opacity=".12"/>'
    )
    for i in range(7):
        svg += label(25 + i * 60, 228, str(i * 50))
    title = names[k] + " · width (m) above and height above outlet (m) below"
    rows = [
        [f"{i * 50}–{i * 50 + 50}", w, 90 - 15 * i, 75 - 15 * i, w * 3, 600, "Burn"]
        for i, w in enumerate(widths[k])
    ]
    return figure(title, svg) + table(
        title,
        [
            "Reach (m)",
            "Width (m)",
            "Start (m)",
            "End (m)",
            "Rain (m³)",
            "Soil (mm)",
            "Cover",
        ],
        rows,
    )


def plot(title, unit, value, top, threshold=False):
    svg = label(50, 20, unit, "start")
    y = lambda v: 188 - 148 * v / top
    for j in range(5):
        v = j * top / 4
        svg += f'<path stroke="#c9d8da" d="M50 {y(v)}H383"/>' + label(
            43, y(v) + 5, f"{v:g}", "end"
        )
    for j in range(7):
        x = 50 + 55 * j
        svg += label(x, 209, str(j * 50)) + f'<path stroke="#dbe4e5" d="M{x} 40V188"/>'
    svg += label(215, 232, "Distance from divide (m) → outlet")
    if threshold:
        svg += (
            f'<path stroke="#172f39" stroke-dasharray="2 3" stroke-width="2" d="M50 {y(4)}H383"/>'
            + label(380, y(4) - 6, "Threshold 4 Pa", "end")
        )
    rows = []
    for k, c in enumerate(colors):
        pts = [(105 + 55 * i, y(value(k, i))) for i in range(6)]
        coords = " ".join(f"{x},{v}" for x, v in pts)
        dash = "8 4" if k else "none"
        svg += f'<polyline points="{coords}" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="{dash}"/>'
        for x, v in pts:
            svg += (
                f'<rect x="{x - 4}" y="{v - 4}" width="8" height="8" fill="{c}"/>'
                if k
                else f'<circle cx="{x}" cy="{v}" r="5" fill="{c}"/>'
            )
    for i in range(6):
        rows.append([50 * (i + 1), *[f"{value(k, i):,.3f}" for k in range(2)]])
    return figure(title, svg) + table(title, ["End (m)", *names], rows)


def comparison():
    rows = []
    for h in (6, 7):
        for k in range(2):
            a = row(k, 5, h)
            rows.append(
                [
                    f"0{h}–0{h + 1} · {names[k]}",
                    sum(a[:2]),
                    a[8],
                    a[3],
                    a[4],
                    a[5],
                    a[6],
                    a[10],
                ]
            )
    return table(
        "Last 50 m · 7 January, local hours",
        [
            "Hour · shape",
            "Water out (m³)",
            "Shear (Pa)",
            "In (kg)",
            "Gain (kg)",
            "Loss (kg)",
            "Out (kg)",
            "Capacity (kg)",
        ],
        rows,
    )


def totals():
    rows = []
    for w, name in zip(
        ["equal", "inward", "single"], ["Rectangle", "Narrowing", "One section"]
    ):
        vals = []
        for mode in ("production", "common"):
            a = cases[
                mode + "/straight-" + w + ("-B" if w == "single" else "-BBB") + "-C2"
            ]["total"]
            vals.extend([a[0], a[3]])
        rows.append([name, *vals])
    return table(
        "7–13 January · changing the calculation interval",
        ["Hillslope", "Usual (m³)", "Usual (kg)", "Matched (m³)", "Matched (kg)"],
        rows,
    )


def grades():
    rows = []
    for g, name in zip(
        ["concave", "straight", "convex"], ["Flattens", "Uniform", "Steepens"]
    ):
        for w, n in zip(["equal", "inward", "outward"], [*names, "Widening"]):
            a = cases["common/" + g + "-" + w + "-BBB-C2"]["total"]
            rows.append([name + " · " + n, a[0], a[4] * 1000, a[3]])
    return table(
        "7–13 January · burned forest, same calculation intervals",
        [
            "Gradient · width",
            "Surface water (m³)",
            "Highest hourly mean (L/s)",
            "Sediment (kg)",
        ],
        rows,
    )


legend = '<p><b class="a">● Rectangle · solid</b> &nbsp; <b class="b">■ Narrowing · dashed</b></p>'
q = lambda k, i: sum(row(k, i)[:2]) / 3.6
parts = {
    "CSS": (here.parents[3] / "tools/pages/theme.css").read_text()
    + (here / "style.css").read_text(),
    "PLAN": plan(0) + plan(1),
    "KEY": legend,
    "WATER": plot("Discharge (L/s)", "Liters per second", q, 160)
    + plot(
        "Discharge per meter (L/s per m)",
        "Liters per second per meter",
        lambda k, i: q(k, i) / widths[k][i],
        3,
    ),
    "STRESS": plot(
        "Water depth in rills (mm)", "Millimeters", lambda k, i: row(k, i)[7], 40
    )
    + plot("Shear stress (Pa)", "Pascals", lambda k, i: row(k, i)[8], 24, True),
    "LOAD": plot("Section gain (kg)", "Kilograms", lambda k, i: row(k, i)[4], 2000)
    + plot(
        "Section gain per area (kg/m²)",
        "Kilograms per square meter",
        lambda k, i: row(k, i)[4] / (50 * widths[k][i]),
        0.8,
    ),
    "LAST": comparison(),
    "TOTAL": totals(),
    "GRADES": grades(),
    "DATA": data,
    "JS": (here / "explore.js").read_text(),
}
html = (here / "report.in").read_text()
for key, value in parts.items():
    html = html.replace("@" + key + "@", value)
Path(sys.argv[2]).write_text(html)
