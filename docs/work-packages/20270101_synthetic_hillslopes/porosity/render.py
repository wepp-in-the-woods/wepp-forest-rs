"""Create the standalone paired report from published numerical evidence."""

import base64
import csv
import io
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
study = here.parent


def read(file):
    with (here / file).open() as f:
        yield from csv.DictReader(f)


def convert(row):
    return {k: (float(v) if v else None) for k, v in row.items()}


totals = {}
for row in read("totals.csv"):
    case, mode = row.pop("case"), row.pop("mode")
    if row.pop("stages"):
        totals.setdefault(case, {})[mode] = convert(row)
sections = {}
for row in read("sections.csv"):
    case, mode = row.pop("case"), row.pop("mode")
    if case in totals:
        sections.setdefault(case, {}).setdefault(mode, []).append(convert(row))
history = {}
for r in read("comparisons.csv"):
    case, stage = r["case"], r["stage"]
    history.setdefault(stage, {})[case] = {
        k.removeprefix("archive_"): float(v)
        for k, v in r.items()
        if k.startswith("archive_")
    }
    if stage == "I4":
        for k, x in history[stage][case].items():
            assert abs(totals[case]["legacy"][k] - x) < 1e-8
geometry = {}
for r in read("../i0/profiles.csv"):
    geometry.setdefault(r["profile"], []).append(
        [
            r["management"],
            float(r["depth_mm"]),
            float(r["rock_fraction"]) * 100,
            float(r["grade_start"]) * 100,
            float(r["grade_end"]) * 100,
        ]
    )
hour = {
    (r["case"], r["mode"], int(r["day"]), int(r["hour"]), int(r["section"])): r
    for r in read("hourly.csv")
}


def description(name):
    special = {
        "receiver-narrow": "Rock above narrowing forest",
        "receiver-wide": "Rock above widening forest",
        "forest-rock-head": "Forest canopy · rock at top",
        "forest-rock-spread": "Forest canopy · rock spread evenly",
    }
    if name in special:
        return "Uniform grade · " + special[name]
    g, rest = name.split("-", 1)
    grade = {"straight": "Uniform grade", "convex": "Steepens", "concave": "Flattens"}[
        g
    ]
    direct = {
        "head": "Forest canopy above outcrop",
        "one": "Single section with rock",
        "omit": "Single section without rock",
        "spread": "Spread rock",
        "common-BBFF": "One depth · burn then forest",
        "common-BBBB": "One depth · burn below rock",
        "common-FFFF": "One depth · forest below rock",
    }
    if rest in direct:
        return grade + " · " + direct[rest]
    if rest.startswith("map-"):
        _, plan, c = rest.split("-")
        return (
            grade
            + " · "
            + {"map": "Map", "area": "Keep areas", "distance": "Keep distances"}[plan]
            + " · lower "
            + ("forest" if c == "F" else "burn")
        )
    shape, cover = rest.split("-", 1)
    width = {
        "equal": "rectangle",
        "single": "single section",
        "inward": "narrows",
        "outward": "widens",
        "free": "free drainage",
    }[shape]
    label = {
        "F": "forest",
        "B": "burn",
        "FFF": "forest",
        "BBB": "burn",
        "RFF": "rock then forest",
        "RBF": "rock, burn, forest",
        "RBB": "rock then burn",
        "FBR": "forest, burn, rock",
        "uniform": "uniform depth",
        "shallow": "shallower downhill",
        "deep": "deeper downhill",
        "shallow-mean": "mean of shallower profile",
        "deep-mean": "mean of deeper profile",
    }[cover]
    return f"{grade} · {width} · {label}"


plans = {key.rsplit("-", 1)[0] for key in totals}
data = {
    "totals": totals,
    "history": history,
    "sections": sections,
    "names": {k: description(k) for k in sorted(plans)},
    "ground": {k: geometry[k] for k in sorted(plans)},
}
modes = {"legacy": "Earlier storage", "corrected": "Corrected"}
export = io.StringIO()
writer = csv.writer(export)
writer.writerow(["Table", "Row", "Field", "Value"])


def number(x):
    if isinstance(x, str):
        return x
    if x is None:
        return "Unavailable"
    if x and abs(x) < 0.005:
        return f"{x:.2e}"
    return f"{x:z,.2f}"


def table(title, heads, rows, long=False):
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    body = ""
    for name, *values in rows:
        cells = ""
        for k, v in zip(heads[1:], values, strict=True):
            writer.writerow([title, name, k, v])
            cells += f"<td>{number(v)}</td>"
        body += f'<tr><th scope="row">{name}</th>{cells}</tr>'
    size = " tall" if long else ""
    return f'<div class="scroller{size}" role="region" aria-label="{title}" tabindex="0"><table><caption>{title}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def weekly(title, pairs, fields):
    return table(
        title,
        ["Hillside and storage", *fields.values()],
        [
            [name + " · " + modes[m], *[totals[case][m][k] for k in fields]]
            for name, case in pairs
            for m in modes
        ],
    )


def series(title, labels, values, scale, step, unit):
    # Paired bars share a zero baseline and a single physical scale.
    bars = ""
    base = 230

    def y(v):
        return base - 200 * v / scale

    for v in range(0, scale + 1, step):
        bars += f'<path d="M60 {y(v)}H535" stroke="#b7cbcf"/><text x="54" y="{y(v) + 5}" text-anchor="end">{v:,}</text>'
    dx = 475 / len(labels)
    for j, (a, b) in enumerate(values):
        x = 60 + dx * (j + 0.5)
        for side, value, col in [(-1, a, "#994205"), (0, b, "#006755")]:
            assert 0 <= value <= scale
            bars += f'<rect x="{x + side * dx * 0.4}" y="{y(value)}" width="{dx * 0.37}" height="{base - y(value)}" fill="{col}"/>'
        if len(labels) < 10 or j % 4 == 0:
            bars += f'<text x="{x}" y="254" text-anchor="middle">{labels[j]}</text>'
    return f'<figure><figcaption>{title}</figcaption><div class="legend"><span class="a">Left · Earlier storage</span><span class="b">Right · Corrected</span></div><svg aria-hidden="true" viewBox="0 0 550 275"><text x="60" y="18">{unit}</text>{bars}</svg></figure>'


def forest():
    case = "straight-equal-RBF-C6"
    rows = []
    for m, label in modes.items():
        a, b = sections[case][m][-2:]
        rows.append(
            [
                label,
                a["load_in_kg"],
                a["gain_kg"] + b["gain_kg"],
                a["loss_kg"],
                b["loss_kg"],
                b["load_out_kg"],
                a["load_in_kg"] - b["load_out_kg"],
            ]
        )
    title = "Sediment across the lower forest · 200–300 m over seven days"
    return (
        '<div class="pair">'
        + series(
            title,
            ["Entering", "Settling", "Leaving"],
            list(zip(*[(r[1], r[3] + r[4], r[5]) for r in rows])),
            8000,
            2000,
            "kg",
        )
        + table(
            title,
            [
                "Storage",
                "Entering (kg)",
                "Pickup (kg)",
                "Settled 200–250 m (kg)",
                "Settled 250–300 m (kg)",
                "Leaving (kg)",
                "Retained (kg)",
            ],
            rows,
        )
        + "</div>"
    )


def returns():
    case = "straight-equal-shallow-C3"
    title = "Water returning from soil at 200–250 m · Hours starting 7–8 January"
    labels = []
    values = []
    rows = []
    for t in range(6, 36):
        d, h = 7 + t // 24, t % 24
        pair = [float(hour[case, m, d, h, 5]["return_m3"]) for m in modes]
        labels.append(f"{h:02d}")
        values.append(pair)
        rows.append([f"{d} Jan {h:02d}:00", *pair])
    return (
        '<div class="pair">'
        + series(title, labels, values, 60, 15, "m³ per hour · local hour below")
        + table(title, ["Start", "Earlier (m³)", "Corrected (m³)"], rows, True)
        + "</div>"
    )


def step_table():
    names = [
        "Map",
        "Keep distances",
        "Keep areas",
        "One soil depth",
        "Forest on soil",
        "Forest canopy over rock",
        "Spread rock",
        "One section",
        "Omit outcrop",
    ]
    plans = [
        "map-map-F",
        "map-distance-F",
        "map-area-F",
        "common-BBFF",
        "common-FFFF",
        "head",
        "spread",
        "one",
        "omit",
    ]
    return table(
        "Wet one-hour storm · Steepening hillside",
        [
            "Representation",
            "Earlier outflow (m³)",
            "Corrected outflow (m³)",
            "Earlier delivery (kg)",
            "Corrected delivery (kg)",
        ],
        [
            [
                name,
                *[
                    totals["convex-" + p + "-C4"][m][k]
                    for k in ["outlet_m3", "outlet_kg"]
                    for m in modes
                ],
            ]
            for name, p in zip(names, plans, strict=True)
        ],
    )


def timing():
    case = "convex-map-map-F-C6"
    return table(
        "First forest section on the map · 200–250 m on 7 January",
        [
            "Hour and storage",
            "Surface in (m³)",
            "Direct out (m³)",
            "Sediment in (kg)",
            "Pickup (kg)",
            "Settled (kg)",
            "Out (kg)",
        ],
        [
            [
                f"{h:02d}:00 · {label}",
                *[
                    float(hour[case, m, 7, h, 5][k])
                    for k in [
                        "arrival_m3",
                        "direct_m3",
                        "load_in_kg",
                        "gain_kg",
                        "loss_kg",
                        "load_out_kg",
                    ]
                ],
            ]
            for h in [8, 9]
            for m, label in modes.items()
        ],
    )


budget = {
    "outlet_m3": "Surface outflow (m³)",
    "gain_kg": "Pickup (kg)",
    "loss_kg": "Settled (kg)",
    "outlet_kg": "Delivered (kg)",
}
data["hours"] = {}
for (case, mode, d, h, i), r in hour.items():
    if case in totals:
        record = (
            data["hours"]
            .setdefault(case, {})
            .setdefault(mode, [[] for _ in range(168)])
        )
        assert len(record[(d - 7) * 24 + h]) == i - 1
        record[(d - 7) * 24 + h].append(
            [
                float(r[k])
                for k in (
                    "arrival_m3",
                    "ground_m3",
                    "infiltration_m3",
                    "direct_m3",
                    "return_m3",
                    "lateral_out_m3",
                    "load_in_kg",
                    "gain_kg",
                    "loss_kg",
                    "load_out_kg",
                )
            ]
        )
parts = {
    "FOREST": forest(),
    "COVER": weekly(
        "Lower cover and storm · Seven days across the whole rectangle",
        [
            (name + " · " + duration, "straight-equal-RB" + code + "-" + c)
            for c, duration in [("C6", "6 hours"), ("C4", "1 hour")]
            for name, code in [("Forest", "F"), ("Burn", "B")]
        ],
        budget,
    ),
    "WIDTH": weekly(
        "Dry start · Burned hillsides after 60 mm in one hour",
        [("Rectangle", "straight-equal-BBB-C2"), ("Narrows", "straight-inward-BBB-C2")],
        {
            "direct_m3": "Direct out (m³)",
            "toe_return_m3": "Return at outlet (m³)",
            "outlet_m3": "Surface outflow (m³)",
            "peak_l_s": "Peak (L/s)",
            "outlet_kg": "Delivered (kg)",
        },
    ),
    "FIRST": table(
        "First soil return · Narrowing burn at 07:00–08:00 on 7 January",
        ["Section", "Earlier (m³)", "Corrected (m³)"],
        [
            [
                f"{50 * (i - 1)}–{50 * i} m",
                *[
                    float(hour["straight-inward-BBB-C2", m, 7, 7, i]["return_m3"])
                    for m in modes
                ],
            ]
            for i in (5, 6)
        ],
    ),
    "SOIL": weekly(
        "Wet start · Forest after 60 mm in twelve hours",
        [
            (label, "straight-" + p + "-C3")
            for label, p in [
                ("One section", "single-F"),
                ("Six uniform", "equal-FFF"),
                ("Shallower downhill", "equal-shallow"),
                ("Deeper downhill", "equal-deep"),
            ]
        ],
        {
            "water_0600_m3": "Water at 06:00 (m³)",
            "internal_return_m3": "Internal return (m³)",
            "toe_return_m3": "Return at outlet (m³)",
            "outlet_m3": "Surface outflow (m³)",
            "outlet_kg": "Delivered (kg)",
        },
    ),
    "RETURN": returns(),
    "STEPS": step_table(),
    "HOUR": timing(),
    "STYLE": "\n".join(
        path.read_text()
        for path in [
            here.parents[3] / "tools/pages/theme.css",
            study / "i1/style.css",
            study / "i4/style.css",
            here / "style.css",
        ]
    ),
    "DATA": json.dumps(data, separators=(",", ":"), allow_nan=False),
    "SCRIPT": (here / "explore.js").read_text(),
}
parts["CSV"] = base64.b64encode(export.getvalue().encode()).decode()
result = (here / "report.in").read_text()
for k, v in parts.items():
    result = result.replace("@" + k + "@", v)
Path(sys.argv[1]).write_text(result)
