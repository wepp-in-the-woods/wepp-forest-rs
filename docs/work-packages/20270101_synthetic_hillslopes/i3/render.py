"""Build a standalone report from the production traces, with a static worked example."""

import base64
import csv
import functools
import json
import operator
import sys
import zlib
from pathlib import Path

here = Path(__file__).resolve().parent
data = json.loads(Path(sys.argv[1]).read_text())
amber = "#ab4606"
pine = "#006755"


def table(title, cols, rows):
    head = "".join(f'<th scope="col">{c}</th>' for c in cols)
    body = ""
    for name, *values in rows:
        body += f'<tr><th scope="row">{name}</th>'
        for v in values:
            text = (
                (f"{v:.4g}" if 0 < v < 0.005 else f"{v:z,.2f}")
                if isinstance(v, float)
                else v
            )
            body += f"<td>{text}</td>"
        body += "</tr>"
    return f'<div class="scroller" role="region" aria-label="{title}" tabindex="0"><table><caption>{title}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def label(x, y, s, a="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{a}">{s}</text>'


def image(title, svg, w, h):
    return f'<figure><figcaption>{title}</figcaption><svg viewBox="0 0 {w} {h}" role="img" aria-label="{title}">{svg}</svg></figure>'


def line(x, y, u, v, color="#bcced0", width=1):
    return f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width="{width}"/>'


def span(i):
    return f"{i * 50}–{i * 50 + 50} m"


def decode(key):
    case = data[key]
    hours, spatial, _detail = json.loads(
        zlib.decompress(base64.b64decode(case["payload"]))
    )
    return (
        case["total"],
        case["sections"],
        hours,
        functools.reduce(operator.iadd, spatial, []),
    )


pairs = {
    k: [decode("straight-equal-" + c + "-" + k) for c in ("RBB", "RBF")]
    for k in ("C4", "C6")
}
burn, forest = "Lower burn", "Lower forest"


def layout():
    title = "Which hectare changes? · 300 m from divide to outlet"
    svg = (
        label(32, 21, "Divide", "start")
        + label(380, 21, "Outlet", "end")
        + label(205, 21, "Flow →")
    )
    for k, name in enumerate((burn, forest)):
        y = 55 + 170 * k
        svg += label(32, y - 9, name, "start")
        for i in range(6):
            x = 32 + i * 58
            fill = ["#e0e6ea", "#ffddbf", "#c0eada" if k else "#ffddbf"][i // 2]
            svg += f'<rect x="{x}" y="{y}" width="58" height="116" fill="{fill}" stroke="#536473"/>'
            svg += label(x + 29, y + 32, i + 1)
        for j, cover in enumerate(("Rock", "Burn", "Forest" if k else "Burn")):
            svg += label(90 + j * 116, y + 81, cover)
    svg += label(32, 376, "Side view · both hillsides", "start") + line(
        32, 389, 380, 493.4, pine, 3
    )
    for i in range(7):
        x = 32 + 58 * i
        svg += line(x, 389 + 17.4 * i, x, 501) + label(x, 519, i * 50)
    svg += label(206, 544, "Distance from divide (m) → outlet")
    rows = [
        [
            span(i),
            100,
            15,
            0 if i < 2 else 600,
            *[
                {"B": "Burn", "R": "Rock", "F": "Forest"}[c[1][i]["management"]]
                for c in pairs["C4"]
            ],
        ]
        for i in range(6)
    ]
    return image(title, svg, 414, 555) + table(
        title, ["Downhill", "Width (m)", "Fall (m)", "Soil (mm)", burn, forest], rows
    )


def dual(title, rows):
    return table(
        title,
        ["Measure", burn, forest],
        [[label, *[fn(*case) for case in pairs["C4"]]] for label, fn in rows],
    )


def water():
    rows = []
    for name, key, where in [
        ("Surface inflow at 200 m", "arrival_m3", 4),
        ("Rain reaching ground", "ground_m3", None),
        ("Infiltration", "entry_m3", None),
        ("Surface out at 300 m", "crossing_m3", 5),
        ("Through soil at 200 m", "lateral_in_m3", 4),
        ("Through soil at 300 m", "lateral_out_m3", 5),
        ("Bottom drainage", "bottom_m3", None),
        ("Evaporation and plant use¹", "net_et_m3", None),
        ("Soil at start of 7 January", "soil_start_m3", None),
        ("Soil at end of 13 January", "soil_end_m3", None),
    ]:
        rows.append(
            (
                name,
                lambda t, s, h, w, key=key, i=where: (
                    s[i][key] if i else sum(a[key] for a in s[4:])
                ),
            )
        )
    return dual("Water in the last 100 m · 60 mm storm · 7–13 January (m³)", rows)


def force():
    return dual(
        "At 300 m · 7 January, 06:00–07:00 · 60 mm storm",
        [
            (n, lambda t, s, h, w, i=i: h[41][i])
            for i, n in [
                (2, "Surface out (m³)"),
                (11, "Rill depth (mm)"),
                (12, "Stress on soil (Pa)"),
                (13, "Critical stress (Pa)"),
                (14, "Transport capacity (kg)"),
                (10, "Sediment out (kg)"),
            ]
        ],
    )


def budget():
    rows = []
    for k, mm in [("C4", 60), ("C6", 100)]:
        for name, (t, *_) in zip([burn, forest], pairs[k]):
            rows.append(
                [
                    f"{mm} mm · {name}",
                    *[
                        t[n]
                        for n in (
                            "to_lower_kg",
                            "lower_pickup_kg",
                            "lower_settled_kg",
                            "outlet_kg",
                        )
                    ],
                ]
            )
    return table(
        "Sediment in the last 100 m · 7–13 January (kg)",
        ["Storm and cover", "In at 200 m", "Pickup", "Deposition", "Out at 300 m"],
        rows,
    )


def sequence():
    rows = []
    for hour, rain in [(8, 20), (9, 50), (10, 10)]:
        for n, (_, s, h, w) in zip([burn, forest], pairs["C6"]):
            a, b = h[hour * 6 + 4 : hour * 6 + 6]
            rows.append(
                [
                    f"{hour:02d}–{hour + 1:02d} · {n}",
                    rain,
                    a[4],
                    b[4],
                    b[2] + b[3],
                    a[7],
                    a[8] + b[8],
                    a[9] + b[9],
                    b[10],
                ]
            )
    return table(
        "Three hours on 7 January · 100 mm storm · last 100 m",
        [
            "Hour and cover",
            "Rain (mm)",
            "At 200 m (m³)",
            "At 250 m (m³)",
            "At 300 m (m³)",
            "In (kg)",
            "Pickup (kg)",
            "Deposition (kg)",
            "Out (kg)",
        ],
        rows,
    )


def chart(k, mm, j):
    name = ["Pickup", "Deposition"][j]
    title = f"{name} · {mm} mm storm · 7–13 January (kg/m)"
    vals = [
        [sum(p[j] for p in w[i : i + 20]) / 10 for i in range(0, 600, 20)]
        for t, s, h, w in pairs[k]
    ]
    high = [80, 50][j]
    assert max(map(max, vals)) <= high
    svg = (
        label(44, 19, "kg/m", "start")
        + label(103, 19, "Rock")
        + label(220, 19, "Burn")
        + label(337, 19, "Lower strip")
    )
    for tick in range(6):
        y = 207 - 34 * tick
        svg += line(45, y, 396, y) + label(39, y + 4, high * tick // 5, "end")
    for i in range(4):
        x = 45 + 117 * i
        svg += line(x, 29, x, 207, "#849da1") + label(x, 227, i * 100)
    for v, color, dash in zip(vals, [amber, pine], ["", "5 3"]):
        path = " ".join(
            f"M{45 + i * 11.7:.1f} {207 - 170 * y / high:.3f}h11.7"
            for i, y in enumerate(v)
        )
        svg += f'<path d="{path}" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}" fill="none"/>'
    svg += label(220, 251, "Distance from divide (m) → outlet")
    rows = [[f"{i * 10}–{i * 10 + 10} m", a, b] for i, (a, b) in enumerate(zip(*vals))]
    return (
        "<div>"
        + image(title, svg, 440, 265)
        + f"<details><summary>Read {name.lower()} values · {mm} mm storm</summary>"
        + table(title, ["Downhill", burn, forest], rows)
        + "</details></div>"
    )


def schedules():
    # Use the paired run records. Only production profiles enter the explorer.
    src = Path(sys.argv[1]).parent
    cases = {}
    with (src / "totals.csv").open() as f:
        for r in csv.DictReader(f):
            cases[r["case"], r["schedule"]] = r
    hourly = {}
    with (src / "hourly.csv").open() as f:
        for r in csv.DictReader(f):
            if (
                r["case"] == "straight-equal-RBF-C6"
                and r["day"] == "7"
                and r["hour"] == "9"
            ):
                hourly[r["schedule"], r["section"]] = r
    steps = [("production", "Hourly"), ("common", "10 min")]
    rows = []
    for k, mm in [("C4", 60), ("C6", 100)]:
        for c, cover in [("RBB", "Burn"), ("RBF", "Forest")]:
            for method, label in steps:
                t = cases[f"straight-equal-{c}-{k}", method]
                rows.append(
                    [
                        f"{mm} mm · {cover} · {label}",
                        *[
                            float(t[key])
                            for key in (
                                "outlet_m3",
                                "lower_pickup_kg",
                                "lower_settled_kg",
                                "outlet_kg",
                            )
                        ],
                    ]
                )
    timing = table(
        "Lower strip and outlet · 7–13 January",
        [
            "Storm, cover and soil update",
            "Surface out (m³)",
            "Pickup (kg)",
            "Deposition (kg)",
            "Out (kg)",
        ],
        rows,
    )
    peak = []
    for m, label in steps:
        a, b = [hourly[m, i] for i in ("5", "6")]
        rain, entry = [float(a[k]) + float(b[k]) for k in ("ground_m3", "entry_m3")]
        inflow, out = float(a["arrival_m3"]), float(b["direct_m3"])
        peak.append(
            [
                label,
                inflow,
                rain,
                entry,
                rain + inflow - entry - out,
                out,
                float(b["settled_kg"]),
            ]
        )
    return timing, table(
        "Lower forest · 100 mm storm · 7 January, 09:00–10:00",
        [
            "Soil update",
            "In (m³)",
            "Ground rain (m³)",
            "Infiltration (m³)",
            "Surface storage gain (m³)",
            "Out (m³)",
            "Deposition in final 50 m (kg)",
        ],
        peak,
    )


def tests():
    rows = []
    for case, label_ in [
        ("straight-equal-RFF", "Rock → forest → forest"),
        ("straight-equal-RBF", "Rock → burn → forest"),
        ("straight-equal-FBR", "Forest → burn → rock"),
        ("forest-rock-head", "Forest · rock uphill"),
        ("forest-rock-spread", "Forest · rock throughout"),
        ("receiver-narrow", "Narrowing below rock"),
        ("receiver-wide", "Widening below rock"),
    ]:
        t = data[case + "-C4"]["total"]
        rows.append(
            [
                label_,
                *[
                    t[n]
                    for n in (
                        "to_middle_m3",
                        "to_lower_m3",
                        "outlet_m3",
                        "loss_kg",
                        "outlet_kg",
                    )
                ],
            ]
        )
    return table(
        "Where surface water crossed and sediment settled · 60 mm storm · 7–13 January",
        [
            "Landscape",
            "100 m (m³)",
            "200 m (m³)",
            "300 m (m³)",
            "Hill deposition (kg)",
            "Out (kg)",
        ],
        rows,
    )


timing, peak = schedules()
html = (here / "report.in").read_text()
for key, value in {
    "STYLE": (here.parents[3] / "tools/pages/theme.css").read_text()
    + (here.parent / "i1/style.css").read_text()
    + (here / "style.css").read_text(),
    "LAYOUT": layout(),
    "WATER": water(),
    "FORCE": force(),
    "TIMING": timing,
    "PEAK": peak,
    "BUDGET": budget(),
    "SEQUENCE": sequence(),
    "CHARTS": "".join(
        chart(k, mm, j) for j in range(2) for k, mm in [("C4", 60), ("C6", 100)]
    ),
    "TESTS": tests(),
    "JS": (here / "explore.js").read_text(),
    "DATA": Path(sys.argv[1]).read_text(),
}.items():
    html = html.replace("@" + key + "@", value)
Path(sys.argv[2]).write_text(html)
