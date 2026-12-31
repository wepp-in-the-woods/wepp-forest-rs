"""Rejoin only demonstrably equivalent field segments before choosing the grid."""

import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pandas as pd
from terrain import ARCH, HERE, digest, expand, physical


def combine(src, target, h):
    target.mkdir(parents=True, exist_ok=True)

    def load(ext):
        return (src / f"p{h}.{ext}").read_text()

    def put(ext, s):
        (target / f"p{h}.{ext}").write_text(s)

    rows = load("slp").splitlines()
    n = int(rows[1])
    header, table = load("sol").split("Any comments:\n")
    sols = []
    lines = table.splitlines()
    assert lines.pop(0).split() == [str(n), "1"]
    for _ in range(n):
        size = int(lines[0].split("'")[4].split()[0]) + 2
        sols.append(lines[:size])
        del lines[:size]
    if lines or any(a != sols[0] for a in sols):
        raise ValueError("material change")
    marker = "used for each OFE\n"
    header2, table = load("man").split(marker)
    lines = table.splitlines()
    years = int(lines[n + 1].split()[0])
    assert len(lines) == n + 2 + years * 2 * n

    # Match the complete schedule and initial index before ignoring a boundary.
    def settings(i):
        return [
            lines[i],
            *[
                lines[n + 2 + 2 * (j * n + i) + k].split("#")[0].strip()
                for j in range(years)
                for k in range(2)
            ],
        ]

    if any(settings(i) != settings(0) for i in range(1, n)):
        raise ValueError("management change")
    put("sol", header + "Any comments:\n1 1\n" + "\n".join(sols[0]) + "\n")
    out = (
        lines[:1]
        + lines[n : n + 2]
        + [lines[n + 2 + 2 * j * n + k] for j in range(years) for k in range(2)]
    )
    put(
        "man",
        header2.replace(f"{n} # number of ofes", "1 # number of ofes")
        + marker
        + "\n".join(out)
        + "\n",
    )
    pts = []
    offset = F(0)
    for label, grade in zip(rows[3::2], rows[4::2], strict=True):
        length = F(label.split()[1])
        q = list(map(F, grade.replace(",", " ").split()))
        points = [
            (offset + x * length, y, False)
            for x, y in zip(q[::2], q[1::2], strict=True)
        ]
        if pts:
            if pts[-1][:2] != points[0][:2]:
                raise ValueError("grade step")
            pts[-1] = (*pts[-1][:2], True)
            points.pop(0)
        pts.extend(points)
        offset += length
    # A shared endpoint that interpolates exactly at model grade precision adds no knot.
    for i in range(len(pts) - 2, 0, -1):
        x, g, edge = pts[i]
        if not edge:
            continue
        a, lo, _ = pts[i - 1]
        b, hi, _ = pts[i + 1]
        if np.float32(float(lo + (hi - lo) * (x - a) / (b - a))) == np.float32(
            float(g)
        ):
            del pts[i]
    ds = " ".join(f"{float(x / offset)}, {float(g)}" for x, g, _ in pts)
    put(
        "slp",
        "\n".join([rows[0], "1", rows[2], f"{len(pts)} {float(offset):.17g}", ds])
        + "\n",
    )


def check(w):
    table = pd.read_csv(HERE / "terrain.csv")
    checks = []
    for row in table.itertuples():
        b, h, n = row.basin, row.hill, row.groups
        base = w / "terrain" / b / str(h) / str(n)
        ref = ARCH / "decks" / b / str(h) / "D"
        combine(base / "group", base / "joined", h)
        dest = base / "fixed"
        dest.mkdir(exist_ok=True)
        expand(base / "joined", dest, h)
        assert all(
            digest(ref / f"p{h}.{ext}") == digest(dest / f"p{h}.{ext}")
            for ext in ["man", "sol"]
        )
        name = f"p{h}.slp"
        test = physical(dest / name)
        good = test == physical(ref / name)
        checks.append(
            {
                "basin": b,
                "hill": h,
                "groups": n,
                "cells": len(test),
                "same_profile": good,
                "slope_bytes": digest(dest / name) == digest(ref / name),
            }
        )
    out = pd.DataFrame(checks)
    assert out.same_profile.all()
    print(out.to_string())
    out.to_csv(HERE / "joined.csv", index=False)
    for name in ["shallow", "deepen"]:
        try:
            combine(w / "decks" / name / "D", w / "reject" / name, 101)
        except ValueError as ex:
            assert str(ex) == "material change"
        else:
            raise AssertionError("lost material boundary")
    # One change in the final year must keep the reporting seam physical.
    src = w / "terrain/blackwood/101/4/group"
    for change, expected in [("man", "management change"), ("slp", "grade step")]:
        bad = w / "reject" / change
        bad.mkdir(parents=True, exist_ok=True)
        for ext in ["man", "slp", "sol"]:
            name = "p101." + ext
            lines = (src / name).read_text().splitlines()
            if change == ext == "man":
                lines[-1] = "      2 # changed final yearly index"
            if change == ext == "slp":
                items = lines[-1].split()
                items[1] = "0.125"
                lines[-1] = " ".join(items)
            (bad / name).write_text("\n".join(lines) + "\n")
        try:
            combine(bad, bad / "out", 101)
        except ValueError as ex:
            assert str(ex) == expected
        else:
            raise AssertionError("lost " + expected)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
