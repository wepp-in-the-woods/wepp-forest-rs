"""Generate the offline I4 report from the audited tables and interval records."""

import base64
import csv
import io
import json
import sys
import zlib
from pathlib import Path

from run import burn, steps

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])
cases = json.loads((root / "data.json").read_text())
labels = [
    "Map",
    "Keep distances",
    "Keep areas",
    "One soil depth",
    "Forest on soil",
    "Forest canopy on rock",
    "Spread rock",
    "One section",
    "Omit rock",
]
layouts = {}
for r in csv.DictReader((here.parent / "i0/profiles.csv").open()):
    layouts.setdefault(r["profile"], []).append(
        [
            float(r[k])
            for k in (
                "start_m",
                "end_m",
                "width_m",
                "grade_start",
                "grade_end",
                "rock_fraction",
                "depth_mm",
            )
        ]
        + [r["management"]]
    )
summary = {}
for r in csv.DictReader((root / "totals.csv").open()):
    key = r.pop("schedule") + "/" + r.pop("case")
    summary[key] = {k: float(v) if v else None for k, v in r.items()}


first = {
    r["case"]: float(r["first_soil_transfer_m3"])
    for r in csv.DictReader((root / "balances.csv").open())
    if r["schedule"] == "production" and r["first_soil_transfer_m3"]
}


def id4(k):
    return "production/convex-" + k + "-C4"


def series(k):
    return summary[id4(k)]


def fmt(v):
    if v is None:
        return "Unavailable"
    if isinstance(v, str):
        return v
    return f"{v:z,.2f}"


export = io.StringIO()
writer = csv.writer(export)
writer.writerow(["Table", "Row", "Column", "Value"])


def table(title, heads, rows):
    head = "".join(f'<th scope="col">{x}</th>' for x in heads)
    body = ""
    for name, *values in rows:
        body += f'<tr><th scope="row">{name}</th>'
        for field, x in zip(heads[1:], values, strict=True):
            writer.writerow([title, name, field, x])
            body += f"<td>{fmt(x)}</td>"
        body += "</tr>"
    return f'<div tabindex="0" class="scroller" role="region" aria-label="{title}"><table><caption>{title}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def plans():
    rows = []
    figs = []
    for label, step in zip(labels[:3], steps[:3], strict=True):
        title = label + " · Distance from divide (m)"
        bars = ""
        data = layouts["convex-" + step]
        for i, (x, end, w, a, b, _, depth, code) in enumerate(data):
            col = {"R": "#455d69", "F": "#006755", "B": "#9a430d"}[code]
            cover = {"R": "Rock", "F": "Forest", "B": "Burn"}[code]
            bars += f'<rect x="{14 + x}" y="{92 - w / 2}" width="{end - x}" height="{w}" fill="{col}" stroke="white"/>'
            rows.append(
                [
                    f"{label} · {i + 1}",
                    f"{x:g}–{end:g}",
                    cover,
                    f"{w:g}",
                    f"{100 * a:.1f}–{100 * b:.1f}",
                    f"{depth:g}",
                    f"{x * 0.1 + x * x / 1500:.2f}–{end * 0.1 + end * end / 1500:.2f}",
                    f"{(end - x) * w / 10000:.2f}",
                    f"{(end - x) * w * 0.06:.0f}",
                ]
            )
        for i, c in enumerate(["Rock", "Burn", "Forest"]):
            x, y = data[i * 2][0], data[i * 2 + 1][1]
            bars += f'<text x="{14 + (x + y) / 2}" y="97" fill="white" font-weight="bold">{c}</text>'
        for x in [0, data[2][0], data[4][0], 300]:
            bars += f'<path d="M{14 + x} 170v6" stroke="#314756"/><text x="{14 + x}" y="193">{x:g}</text>'
        bars += '<text x="164" y="224">Fall from the divide (m)</text><path d="M14 240 Q164 255 314 330" fill="none" stroke="#174d44" stroke-width="3"/>'
        for x, *_ in data:
            bars += f'<path d="M{14 + x} 240v{x * 0.1 + x * x / 1500}" stroke="#667d86" stroke-dasharray="3 2"/>'
        bars += '<text x="14" y="264">0</text><text x="312" y="313">90</text>'
        figs.append(
            f'<div><strong>{title}</strong><svg aria-hidden="true" viewBox="0 0 328 341" text-anchor="middle">{bars}</svg></div>'
        )
    title = "Three plans · Divide at left, outlet at right"
    return (
        f'<figure><figcaption>{title}</figcaption><div class="plans">{"".join(figs)}</div></figure>'
        + table(
            title,
            [
                "Plan · section",
                "Distance (m)",
                "Cover",
                "Width (m)",
                "Grade (%)",
                "Soil (mm)",
                "Fall from divide (m)",
                "Area (ha)",
                "Rain (m³)",
            ],
            rows,
        )
    )


def differences(i):
    cur = series(steps[i])
    prev = series(steps[i - 1 if i > 2 else 0])

    def delta(key, ref):
        d = cur[key] - ref[key]
        return f"{d:+,.2f}" if d else "0"

    return [
        labels[i],
        cur["outlet_m3"],
        delta("outlet_m3", prev),
        delta("outlet_m3", series(steps[0])),
        cur["outlet_kg"],
        delta("outlet_kg", prev),
        delta("outlet_kg", series(steps[0])),
    ]


def cover():
    rows = []
    for label, step, b in zip(labels[:4], steps[:4], burn, strict=True):
        a, z = series(step), series(b)
        rows.append(
            [
                label,
                z["outlet_kg"],
                a["outlet_kg"],
                z["outlet_kg"] - a["outlet_kg"],
                z["outlet_m3"] - a["outlet_m3"],
            ]
        )
    return table(
        "Only the lower cover changes within each pair · 60 mm in one hour",
        [
            "Plan",
            "Lower burn (kg)",
            "Lower forest (kg)",
            "Less delivered (kg)",
            "Less runoff (m³)",
        ],
        rows,
    )


def storm():
    key = "production/convex-map-map-F-C6"
    title = "7 January · Sediment at the lower forest, 200–300 m"
    chart = ""
    rows = []
    for y in [0, 2000, 4000, 6000]:
        py = 191 - y / 35
        chart += f'<path stroke="#c4d4d6" d="M59 {py}H452"/><text x="53" y="{py + 5}" text-anchor="end">{y:,}</text>'
    for i, rain in enumerate([5, 10, 20, 50, 10, 5]):
        h = 6 + i
        a, b = cases[key][0][h][4:6]
        x = 93 + i * 65
        for k, (v, col) in enumerate([(a[7], "#ab4606"), (b[10], "#006755")]):
            chart += f'<rect x="{x - 21 + k * 22}" y="{191 - v / 35}" fill="{col}" height="{v / 35}" width="19"/>'
        chart += f'<text x="{x}" y="215" text-anchor="middle">{h:02d}:00</text>'
        rows.append([f"{h:02d}:00", str(rain), a[7], a[8] + b[8], a[9] + b[9], b[10]])
    return (
        f'<div class="pair"><figure><figcaption>{title}</figcaption><div class="legend"><span class="a">Left · Entering (kg)</span><span class="b">Right · Leaving (kg)</span></div><svg viewBox="0 0 464 233" role="img" aria-label="Almost all the entering mass settled during the hour starting at 08:00. More sediment left than entered at 09:00.">{chart}</svg></figure>'
        + table(
            title,
            [
                "Start",
                "Rain (mm)",
                "In (kg)",
                "Pickup (kg)",
                "Settled (kg)",
                "Out (kg)",
            ],
            rows,
        )
        + "</div>"
    )


def encode(record):
    return base64.b64encode(
        zlib.compress(
            json.dumps(record, separators=(",", ":"), allow_nan=False).encode(), 9
        )
    ).decode()


data = {
    "labels": dict(zip(steps, labels, strict=True))
    | dict(zip(burn, [x + " · lower burn" for x in labels[:4]], strict=True)),
    "steps": steps,
    "burn": burn,
    "totals": summary,
    "layouts": {
        p: vals for p, vals in layouts.items() if "production/" + p + "-C4" in cases
    },
    "records": {k: encode(v) for k, v in cases.items()},
}
parts = {
    "STYLE": "\n".join(
        p.read_text()
        for p in [
            here.parents[3] / "tools/pages/theme.css",
            here.parent / "i1/style.css",
            here / "style.css",
        ]
    ),
    "PLANS": plans(),
    "FLOW": table(
        "Weekly surface water and sediment · Lower forest intact",
        [
            "Plan",
            "To burn (m³)",
            "To forest (m³)",
            "Into forest soil (m³)",
            "Out (m³)",
            "To forest (kg)",
            "Out (kg)",
        ],
        [
            [
                label,
                series(k)["to_middle_m3"],
                series(k)["lower_in_m3"],
                sum(r[4][1] + r[5][1] for r in cases[id4(k)][0]),
                series(k)["outlet_m3"],
                series(k)["lower_in_kg"],
                series(k)["outlet_kg"],
            ]
            for label, k in zip(labels[:3], steps[:3], strict=True)
        ],
    ),
    "FIRST": table(
        "First burned section · Water through soil on 1 January and surface flow on 7 January",
        [
            "Plan",
            "Soil out at 00:00 on 1 Jan (m³)",
            "Soil water on whole hill at 06:00 on 7 Jan (m³)",
            "Surface in at 06:00 (m³)",
            "Shear at 06:00 (Pa)",
            "Pickup at 06:00 (kg)",
        ],
        [
            [
                label,
                first["convex-" + k + "-C4"],
                series(k)["opening_0600_m3"],
                r[4],
                r[14],
                r[8],
            ]
            for label, k in zip(labels[:3], steps[:3], strict=True)
            for r in [cases[id4(k)][0][6][2]]
        ],
    ),
    "COVER": cover(),
    "CHANGES": table(
        "Weekly amounts and changes · A plus sign means more left the hillside",
        [
            "Representation",
            "Runoff (m³)",
            "Step (m³)",
            "From map (m³)",
            "Delivery (kg)",
            "Step (kg)",
            "From map (kg)",
        ],
        [differences(i) for i in [0, 2, 3, 4, 5, 6, 7, 8]],
    ),
    "STORAGE": table(
        "Space and water in soil before rain · 7 January at 06:00",
        [
            "Representation",
            "Capacity (m³)",
            "Water in soil (m³)",
            "Space left (m³)",
            "Rain intercepted over week (m³)",
        ],
        [
            [
                label,
                *[
                    series(k)[field]
                    for field in (
                        "capacity_m3",
                        "opening_0600_m3",
                        "space_0600_m3",
                        "interception_m3",
                    )
                ],
            ]
            for label, k in zip(labels, steps, strict=True)
        ],
    ),
    "STORM": storm(),
    "TIMING": table(
        "Weekly deposition across the whole hill · 100 mm in six hours",
        ["Plan", "Production (kg)", "Fixed exchange (kg)", "Production delivery (kg)"],
        [
            [
                label,
                summary["production/convex-" + k + "-C6"]["loss_kg"],
                summary["common/convex-" + k + "-C6"]["loss_kg"],
                summary["production/convex-" + k + "-C6"]["outlet_kg"],
            ]
            for label, k in zip(labels[:3], steps[:3], strict=True)
        ],
    ),
    "OTHER": table(
        "Sediment delivery · Widening hillside, 60 mm in one hour",
        ["Plan", "Dry start (kg)", "Wet start (kg)"],
        [
            [
                label,
                *[summary[f"production/concave-{k}-C{c}"]["outlet_kg"] for c in (2, 4)],
            ]
            for label, k in zip(labels[:3], steps[:3], strict=True)
        ],
    ),
    "SCRIPT": (here / "explore.js").read_text(),
    "DATA": json.dumps(data, allow_nan=False, separators=(",", ":")),
}
parts["CSV"] = base64.b64encode(export.getvalue().encode()).decode()
text = (here / "report.in").read_text()
for k, v in parts.items():
    text = text.replace("@" + k + "@", v)
Path(sys.argv[2]).write_text(text)
