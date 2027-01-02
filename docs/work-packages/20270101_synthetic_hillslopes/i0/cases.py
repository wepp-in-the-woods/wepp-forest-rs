"""I0 input factory. Run in scratch with the archived input extract."""

import datetime
import json
from copy import deepcopy
from pathlib import Path

INPUT = json.loads(Path(__file__).with_name("inputs.json").read_text())
VEG = INPUT["management"]
WIDTH = dict(
    equal=[100] * 6,
    inward=[150, 130, 110, 90, 70, 50],
    outward=[50, 70, 90, 110, 130, 150],
)
GRADES = dict(straight=(30, 30), concave=(50, 10), convex=(10, 50))
RAIN = dict(
    C1=[5] * 12,
    C2=[60],
    C3=[5] * 12,
    C4=[60],
    C5=[],
    C6=[5, 10, 20, 50, 10, 5],
    C7=[5] * 12,
    C8=[],
)
MODEL = "1872d0741c40138299178bd1e1627f0c7bbb04ce"


def text(seq):
    return "".join(f"{row}\n" for row in seq)


def weather(key):
    lines = [
        "5.30",
        "1 1 0",
        "Synthetic warm hillslope",
        "Latitude Longitude Elevation (m) Obs. Years Beginning Year Years Simulated",
        "45.0 -120.0 1000.0 30 1980 1",
    ]
    for label, v in [
        ("max temperature (C)", 20),
        ("min temperature (C)", 10),
        ("solar radiation (Langleys/day)", 180),
        ("precipitation (mm)", 10),
    ]:
        lines += ["Observed monthly ave " + label, " ".join([str(v)] * 12)]
    lines += [
        "day mon year nbrkpt tmax tmin rad vwind wind tdpt",
        "                    (C)  (C) (l/d) (m/s) (deg) (C)",
    ]
    for d in range(1, 367):
        day = datetime.date(1980, 1, 1) + datetime.timedelta(days=d - 1)
        pts = []
        if d in range(2, 6) and key not in ("C1", "C2"):
            pts = ["6 0", "18 100" if key in ("C7", "C8") else "18 50"]
        if d == 7 and RAIN[key]:
            rates = RAIN[key]
            pts = ["6 0"] + [
                f"{6 + j} {sum(rates[:j])}" for j in range(1, len(rates) + 1)
            ]
        lines += [f"{day.day} {day.month} 1980 {len(pts)} 20 10 180 2 170 7", *pts]
    return text(lines)


def management(covers):
    choices = list(dict.fromkeys(covers))
    ids = [choices.index(c) + 1 for c in covers]
    n = len(choices)
    lines = ["98.4", len(ids), 1, n]
    for c in choices:
        lines.extend(VEG[c]["plant"])
    lines.extend([0, n])
    for i, c in enumerate(choices, 1):
        init = VEG[c]["initial"].copy()
        init[6] = i
        lines.extend(init)
    lines.extend([0, 0, 0, n])
    for i, c in enumerate(choices, 1):
        lines.extend(
            [f"Year {c}", "(null)", "(null)", "(null)", 1, i, 0, 0, 0, 2, 0, 0, 0, 0, 3]
        )
    lines.extend(["Manage", "I0", "1980", "Rainfed", len(ids), *ids, 1, 1])
    for i in ids:
        lines.extend([1, i])
    pmet = [n] + [
        VEG[c]["plant"][0] + f",0.95,0.8,{i},cover_{c}"
        for i, c in enumerate(choices, 1)
    ]
    return text(lines), text(pmet)


def profile(cover, depth, rock, free):
    item = dict(source_key="synthetic-1652106", rock_area_fraction=rock, mineral=None)
    if rock < 1:
        m = deepcopy(INPUT["mineral"])
        m["layers"][0]["bottom_mm"] = depth
        if free:
            m["bottom_boundary"]["enabled"] = 0
        item.update(mineral=m, specialization=VEG[cover]["surface"])
    return item


def geometry(grade, widths, lengths, shared=False):
    a, b = GRADES[grade]
    gradient = lambda x: (a + (b - a) * x / 300) / 100
    lines = ["97.5" if shared else "2023.3", len(widths)]
    x = 0
    for width, length in zip(widths, lengths, strict=True):
        if not shared:
            lines.append(
                f"180 {width} {1000 - x * (gradient(0) + gradient(x)) / 2:.12f}"
            )
        elif x == 0:
            lines.append("180 100")
        lines.extend(
            [f"2 {length}", f"0, {gradient(x):.15g} 1, {gradient(x + length):.15g}"]
        )
        x += length
    return text(lines)


def deck(
    grade="straight",
    widths=WIDTH["equal"],
    lengths=None,
    cover="FFFFFF",
    depths=None,
    rocks=None,
    free=False,
    shared=False,
):
    n = len(widths)
    if lengths is None:
        lengths = [300 // n] * n
    if depths is None:
        depths = [600] * n
    if rocks is None:
        rocks = [int(c == "R") for c in cover]
    soil = dict(
        schema="wepp-forest-soil-v2",
        frost_and_conductivity_adjustment=True,
        ofes=[
            profile(c, d, r, free) for c, d, r in zip(cover, depths, rocks, strict=True)
        ],
    )
    man, plants = management(cover)
    return {
        "p.slp": geometry(grade, widths, lengths, shared),
        "p.man": man,
        "pmetpara.txt": plants,
        "p.soil.yaml": json.dumps(soil, sort_keys=True) + "\n",
        "run.toml": """schema = "wepp-forest-hillslope-runfile-v2"
run_name = "I0"
unit_system = "metric"
years = 1
hillslope_id = 1
water_balance = "hourly"
distributed_hydrology = true
[inputs]
management = "p.man"
slope = "p.slp"
soil = "p.soil.yaml"
climate = "p.cli"
pmetpara = "pmetpara.txt"
[outputs]
format = "parquet"
pass = "H1.hbp"
""",
    }


def write(path, inputs):
    path.mkdir(parents=True, exist_ok=True)
    for name, body in inputs.items():
        (path / name).write_text(body)


def matrix():
    """Use a single identity for shared controls across stages."""
    for grade in GRADES:
        for width, widths in WIDTH.items():
            stem = f"{grade}-{width}"
            for patches in ("FFF", "BBB", "RFF", "RBF", "RBB", "FBR"):
                yield (
                    stem + "-" + patches,
                    dict(
                        grade=grade,
                        widths=widths,
                        cover="".join(c * 2 for c in patches),
                    ),
                )
            for name, seq in [("shallow", [900, 600, 300]), ("deep", [300, 600, 900])]:
                depths = [d for d in seq for _ in range(2)]
                yield stem + "-" + name, dict(grade=grade, widths=widths, depths=depths)
                if width != "equal":
                    avg = sum(d * w for d, w in zip(depths, widths)) / sum(widths)
                    yield (
                        stem + "-" + name + "-mean",
                        dict(grade=grade, widths=widths, depths=[avg] * 6),
                    )
        for c in "FB":
            yield f"{grade}-single-{c}", dict(grade=grade, widths=[100], cover=c)
            yield f"{grade}-shared-{c}", dict(grade=grade, shared=True, cover=c * 6)
    for name, depths in [
        ("uniform", [600] * 6),
        ("shallow", [900, 900, 600, 600, 300, 300]),
    ]:
        yield f"straight-free-{name}", dict(free=True, depths=depths)
    for label, tail in [("narrow", [160, 120, 80, 40]), ("wide", [40, 80, 120, 160])]:
        yield f"receiver-{label}", dict(widths=[100, 100] + tail, cover="RRFFFF")
    # Identical forest canopy in these two, including the exposed ground.
    yield "forest-rock-head", dict(rocks=[1, 1, 0, 0, 0, 0])
    yield "forest-rock-spread", dict(rocks=[1 / 3] * 6)
    for grade, width in [("convex", "inward"), ("concave", "outward")]:
        w = WIDTH[width]
        match = [v // 2 for v in w]
        ref_depths = [900, 900, 600, 600, 300, 300]
        avg = sum(d * v for d, v in zip(ref_depths[2:], w[2:])) / sum(w[2:])
        for position, opts in [
            ("map", dict(widths=w)),
            ("distance", {}),
            ("area", dict(lengths=match)),
        ]:
            for toe in "FB":
                yield (
                    f"{grade}-map-{position}-{toe}",
                    dict(
                        grade=grade, cover="RRBB" + toe * 2, depths=ref_depths, **opts
                    ),
                )
        for tail in ("BBFF", "BBBB", "FFFF"):
            yield (
                f"{grade}-common-{tail}",
                dict(grade=grade, cover="RR" + tail, depths=[avg] * 6, lengths=match),
            )
        exp = sum(w[:2]) / sum(w)
        yield (
            f"{grade}-head",
            dict(
                grade=grade, depths=[avg] * 6, rocks=[1, 1, 0, 0, 0, 0], lengths=match
            ),
        )
        yield (
            f"{grade}-spread",
            dict(grade=grade, depths=[avg] * 6, rocks=[exp] * 6, lengths=match),
        )
        for name, f in [("one", exp), ("omit", 0)]:
            yield (
                f"{grade}-{name}",
                dict(grade=grade, widths=[100], cover="F", rocks=[f], depths=[avg]),
            )
