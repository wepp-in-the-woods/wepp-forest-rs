"""Build a standalone report from the production traces, with a static worked example."""

import base64
import json
import sys
import zlib
from pathlib import Path

here = Path(__file__).resolve().parent
data = json.loads(Path(sys.argv[1]).read_text())
flat, shallow = [data["straight-equal-" + s + "-C3"] for s in ("FFF", "shallow")]
times = shallow["hours"]
amber = "#ab4606"
pine = "#006755"


def table(title, cols, rows):
    head = "".join(f'<th scope="col">{c}</th>' for c in cols)
    body = ""
    for name, *values in rows:
        body += f'<tr><th scope="row">{name}</th>'
        for v in values:
            text = (
                (f"{v:.4g}" if 0 < v < 0.005 else f"{v:,.2f}")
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


def layout():
    title = "From divide to outlet · forest on a 100 m wide rectangle"
    svg = (
        label(34, 20, "Divide", "start")
        + label(382, 20, "Outlet", "end")
        + label(209, 20, "Flow →")
    )
    for i in range(6):
        x = 34 + i * 58
        svg += f'<rect x="{x}" y="29" width="58" height="116" fill="#d4eae2" stroke="{pine}"/>'
        svg += label(x + 29, 93, f"{i + 1}")
    for k, depths in enumerate(([600], [600] * 6, [900, 900, 600, 600, 300, 300])):
        y = 174 + k * 164
        svg += label(
            34,
            y,
            [
                "One column · 600 mm",
                "Six columns · 600 mm",
                "Six columns · shallower downhill",
            ][k],
            "start",
        )
        for i, d in enumerate(depths):
            x = 34 + 58 * i
            t = y + 12 + 17.4 * i
            w = 348 / len(depths)
            h = d * 0.045
            fill = ["#dce4e5", "#f9dbc4", "#bde4d8"][k]
            svg += f'<path d="M{x} {t}l{w} {w * 0.3}v{h}l{-w} {-w * 0.3}Z" fill="{fill}" stroke="#36545c"/>'
            svg += label(x + w / 2, t + 0.15 * w - 4, d)
    for i in range(7):
        svg += label(34 + 58 * i, 665, i * 50)
    svg += label(208, 688, "Distance from divide (m) → outlet")
    rows = [["0–300 m · One column", 100, 90, 600, "Forest"]]
    for i in range(6):
        rows.extend(
            [
                [span(i) + " · " + n, 100, 15, int(c["shape"][i][1]), "Forest"]
                for n, c in [("Uniform", flat), ("Shallow", shallow)]
            ]
        )
    return image(title, svg, 416, 700) + table(
        title, ["Reach and soil", "Width (m)", "Fall (m)", "Depth (mm)", "Cover"], rows
    )


def storage():
    title = "Space for more water at 06:00 on 7 January (m³)"
    svg = label(52, 25, "Available volume (m³)", "start")
    for v in range(0, 1501, 300):
        y = 217 - v * 0.12
        svg += line(51, y, 400, y) + label(45, y + 5, v, "end")
    for i in range(6):
        x = 52 + i * 57
        for k, case in enumerate((flat, shallow)):
            v = case["hours"][6][i][0]
            y = 217 - v * 0.12
            color = [amber, pine][k]
            svg += f'<rect x="{x + 5 + 24 * k}" y="{y}" width="19" height="{217 - y}" fill="{color}"/>'
            svg += label(x + 14 + 24 * k, 236, "U" if not k else "S")
        svg += label(x + 27, 257, 50 * (i + 1))
    svg += label(218, 280, "Section end from divide (m) → outlet")
    rows = []
    for i in range(6):
        rows.append(
            [
                span(i),
                flat["hours"][6][i][0],
                shallow["shape"][i][2],
                shallow["shape"][i][2] - times[6][i][0],
                times[6][i][0],
            ]
        )
    return image(title, svg, 416, 292) + table(
        title, ["Reach", "U · space", "S · capacity", "S · water", "S · space"], rows
    )


def stamp(t):
    return f"{7 + t // 24} Jan {t % 24:02d}–{t % 24 + 1:02d}"


def fill():
    return table(
        "Space at the start of each hour · shallower downhill (m³)",
        ["7 January", "200–250 m", "250–300 m"],
        [
            [f"{t:02d}:00", *(a[0] for a in times[t][4:])]
            for t in (6, 8, 9, 12, 16, 17, 18)
        ],
    )


def transfer():
    rows = []
    for t in [16, 17, 18, 23, 24]:
        a, b = times[t][4:]
        rows.append([stamp(t), a[4], a[5], b[9], b[6], b[4] + b[5]])
    return table(
        "From the fifth section to the outlet · shallower downhill (m³)",
        [
            "Local hour",
            "Direct at 250 m",
            "New return at 250 m",
            "Earlier return received",
            "Surface arrival",
            "Out at 300 m",
        ],
        rows,
    )


def hydro():
    title = "Water leaving the outlet each hour · shallower downhill (m³)"
    svg = label(48, 20, "Volume (m³)", "start")
    for v in range(0, 61, 15):
        y = 190 - 2.55 * v
        svg += line(46, y, 649, y) + label(38, y + 5, v, "end")
    for i, name in [
        (0, "06"),
        (6, "12"),
        (12, "18"),
        (18, "00"),
        (24, "06"),
        (30, "12"),
    ]:
        x = 48 + 20 * i
        svg += label(x, 213, name)
        if i in (12, 18):
            svg += line(x, 32, x, 191, "#47636b", 1.6)
    svg += (
        label(166, 50, "Rain, 7 January")
        + label(288, 21, "Rain ends")
        + label(524, 50, "8 January")
    )
    rows = []
    for t in range(6, 36):
        x = 48 + 20 * (t - 6)
        direct, ret = times[t][5][4:6]
        y = 190 - direct * 2.55
        svg += (
            f'<rect x="{x + 2}" y="{y}" width="16" height="{190 - y}" fill="{pine}"/>'
        )
        if ret:
            svg += f'<rect x="{x + 2}" y="{y - ret * 2.55}" width="16" height="{ret * 2.55}" fill="{amber}"/>'
            svg += label(x + 10, y - ret * 2.55 - 6, "R")
        rows.append([stamp(t), direct, ret, direct + ret])
    svg += label(347, 237, "Local hour at start of interval")
    return image(title, svg, 694, 250) + table(
        title, ["Local hour", "Direct", "Local return", "Total"], rows
    )


def controls():
    rows = []
    for name, case in [
        ("One column", "single-F"),
        ("Uniform", "equal-FFF"),
        ("Shallower downhill", "equal-shallow"),
        ("Deeper downhill", "equal-deep"),
        ("Uniform · free", "free-uniform"),
        ("Shallower · free", "free-shallow"),
    ]:
        a = data["straight-" + case + "-C3"]["total"]
        rows.append(
            [name, *[a[k + "_m3"] for k in ["opening", "bottom", "return", "outlet"]]]
        )
    return table(
        "Same rain, six soil arrangements · 7–13 January (m³)",
        [
            "Calculation",
            "Soil at 06:00 on 7 Jan",
            "Bottom drainage",
            "All return",
            "Surface out",
        ],
        rows,
    )


def encode(case):
    # Keep the original floating-point records. Decode only the visible pair.
    raw = json.dumps(case["hours"], separators=(",", ":")).encode()
    return {
        "shape": case["shape"],
        "total": case["total"],
        "hours": base64.b64encode(zlib.compress(raw)).decode(),
    }


html = (here / "report.in").read_text()
for key, value in {
    "STYLE": (here.parents[3] / "tools/pages/theme.css").read_text()
    + (here.parent / "i1/style.css").read_text()
    + (here / "style.css").read_text(),
    "LAYOUT": layout(),
    "STORAGE": storage(),
    "FILL": fill(),
    "TRANSFER": transfer(),
    "FLOW": hydro(),
    "CHECK": controls(),
    "JS": (here / "explore.js").read_text(),
    "DATA": json.dumps({k: encode(v) for k, v in data.items()}, separators=(",", ":")),
}.items():
    html = html.replace("@" + key + "@", value)
Path(sys.argv[2]).write_text(html)
