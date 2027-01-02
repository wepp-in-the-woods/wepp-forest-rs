"""Standalone rectangular decision report. Run with the project Python."""

import base64
import csv
import io
import sys
from pathlib import Path

import pandas as pd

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


here = Path(__file__).resolve().parent
events = pd.read_csv(here / "events.csv").set_index(["hill", "hour", "schedule"])
scores = pd.read_csv(here / "scores.csv").set_index(["hill", "schedule"])
summary = pd.read_csv(here / "summary.csv").set_index("schedule")
schedules = {
    "hour": "Hourly",
    "adaptive": "Original adaptive",
    "carry": "Extended",
    "ten": "Fixed 10 min",
}
names = {
    "adaptive": "Original adaptive",
    "force": "One hour longer",
    "ten": "Fixed 10 min",
}
title = "Hillslope 581 · Outlet volume in m³ · 6 June 1996"
values = [
    [f"{h}:00", *[events.at[(581, h, k), "volume_m3"] for k in names]]
    for h in range(15, 21)
]


def graph():
    grid = ""
    for v in range(0, 51, 10):
        y = 221 - 4 * v
        grid += f'<path d="M38 {y}H458" stroke="#b9cbcc"/><text x="30" y="{y + 5}" text-anchor="end">{v}</text>'
    for j, row in enumerate(values):
        grid += f'<text x="{48 + 80 * j}" y="246" text-anchor="middle">{row[0]}</text>'
    curves = key = ""
    for i, (name, color, dash, mark) in enumerate(
        zip(
            names.values(),
            ["#4b519c", "#843b61", "#006755"],
            ["", "8 5", "3 3"],
            "●■▲",
            strict=True,
        )
    ):
        pts = [(48 + 80 * j, 221 - 4 * row[i + 1]) for j, row in enumerate(values)]
        points = " ".join(f"{x},{y}" for x, y in pts)
        key += f'<span style="color:{color}">{mark} {name}</span>'
        curves += f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{dash or "none"}"/>'
        for x, y in pts:
            shape = [
                '<circle r="6"/>',
                '<rect x="-5" y="-5" width="10" height="10"/>',
                '<path d="M0 -6L6 5H-6Z"/>',
            ][i]
            curves += f'<g transform="translate({x} {y})" fill="{color}" stroke="white">{shape}</g>'
    return f"""<figure><figcaption>{title}</figcaption>
<div class="key" aria-hidden="true">{key}</div>
<svg viewBox="0 0 480 264" role="img" aria-label="The original spike at 16:00 moves to 17:00 with one extra hour of frequent updates. Fixed ten-minute exchange gives a steady decline. The table gives all values.">{grid}{curves}</svg></figure>"""


def gap(h, k):
    a = scores.loc[h, k]
    return a.hourly_m3 / a.ref_m3 * 100


def timing():
    df = pd.read_csv(here / "benchmark.csv")
    agg = (
        df.groupby(["schedule", "hill"])[["wall_s", "cpu_s"]]
        .mean()
        .groupby("schedule")
        .sum()
    )
    rss = df.groupby("schedule").max_mib.max()
    change = 100 * (agg.cpu_s["carry"] / agg.cpu_s["hour"] - 1)
    saving = 100 * (1 - agg.cpu_s["carry"] / agg.cpu_s["ten"])
    times = table(
        "Five complete histories · Four repetitions per rule",
        ["Rule", "Wall time (s)", "CPU time (s)", "Peak memory (MiB)"],
        [
            [label, agg.wall_s[k], agg.cpu_s[k], rss[k]]
            for k, label in schedules.items()
        ],
    )
    return f"""<p>We timed each hillside with one worker. Wall and processor (CPU) times sum the five hillside averages. The five jobs ran concurrently, so the sum of their wall times exceeds the elapsed time for the batch. Peak memory gives the largest resident memory for one job in mebibytes (MiB).</p>{times}
<p>The extended rule used {change:.1f}% more processor time than hourly exchange and {saving:.1f}% less than fixed ten minutes on this workload.</p>"""


data = {
    "STYLE": (here.parents[3] / "tools/pages/theme.css").read_text()
    + (here.parent / "i1/style.css").read_text(),
    "GRAPH": graph(),
    "STORM": table(title, ["Start", *names.values()], values),
    "TEST": table(
        "Outlet volume in the affected hour · m³",
        ["Soil calculation", "581 · 6 Jun 1996 at 16:00", "350 · 24 Oct 2010 at 04:00"],
        [
            [
                name,
                events.at[(581, 16, k), "volume_m3"],
                events.at[(350, 4, k), "volume_m3"],
            ]
            for k, name in [
                ("adaptive", "Original adaptive"),
                ("steps", "Extra drainage steps"),
                ("freeze", "Six exchanges, space updates withheld"),
                ("force", "Six exchanges with space updates"),
            ]
        ],
    ),
    "GAPS": table(
        "Hourly outlet volume gap from 30 seconds · %",
        ["Hillslope", *schedules.values()],
        [[str(h), *[gap(h, k) for k in schedules]] for h in [350, 547, 548, 549, 581]]
        + [["All five", *summary.loc[list(schedules), "hourly"].values]],
    ),
    "MASS": table(
        "Daily sediment comparison with 30 seconds · All five hillsides · %",
        ["Rule", "Capture", "Excess", "Delivery gap"],
        [
            [name, *summary.loc[k, ["capture", "excess", "delivery"]].values]
            for k, name in schedules.items()
        ],
    ),
    "COST": timing(),
}
data["CSV"] = base64.b64encode(export.getvalue().encode()).decode()
html = (here / "report.in").read_text()
for k, v in data.items():
    html = html.replace("@" + k + "@", v)
Path(sys.argv[1]).write_text(html)
