"""Trace each calibrated OFE to its generated and cover-specific input files."""

import csv
import sys
from functools import cache
from pathlib import Path

import pandas as pd
from replay import HERE


def profiles(lines):
    rows = []
    for line in lines:
        fields = line.split()
        if len(fields) == 11 and fields[0][0].isdigit():
            rows.append(tuple(map(float, fields)))
        if line.startswith("1 ") and len(fields) == 3 and rows:
            yield rows
            rows = []


@cache
def source(path):
    (profile,) = profiles(path.read_text().splitlines())
    return profile


def pair(profile):
    n = next(i for i, r in enumerate(profile) if r[0] == 200)
    return profile[n], profile[n + 1]


def inventory(runs, project):
    with (project / "disturbed/disturbed_land_soil_lookup.csv").open() as f:
        lookup = {(r["stext"], r["luse"]): r["avke"] for r in csv.DictReader(f)}
    sites = (
        pd.read_csv(HERE.parent / "hills.csv")
        .query("model == 'D' and period == 'outside'")
        .set_index("hill")
    )
    for h, site in sites.iterrows():
        lines = (runs / f"p{h}.sol").read_text().splitlines()
        names = [
            Path(s[2:]).name
            for s in lines
            if s.startswith("# /") and s.endswith(".sol")
        ]
        slope = (runs / f"p{h}.slp").read_text().splitlines()
        areas = [float(l.split()[1]) * float(slope[2].split()[1]) for l in slope[3::2]]
        assert len(names) == site.ofes and abs(sum(areas) - site.area_m2) < 0.01
        for i, (name, profile, area) in enumerate(
            zip(names, profiles(lines), areas, strict=True), 1
        ):
            mukey, texture, *cover = Path(name).stem.split("-")
            raw = source(project / f"soils/{mukey}.sol")
            land = source(project / "soils" / name)
            avke = lookup[texture, cover[0]] if cover else ""
            for a, b, c in zip(raw, land, profile, strict=True):
                assert a[0] == b[0] == c[0] and a[3] == b[3]
                assert c[3] == (25 if b[3] == 10 else 1)
                assert (
                    b[2] == c[2] == (float(avke) if avke and a[0] <= 200 else a[2])
                ), (h, i, name, a, b)
            u, l = pair(raw)
            x, y = pair(profile)
            yield {
                "hill": h,
                "ofe": i,
                "area_m2": area,
                "mukey": mukey,
                "texture": texture,
                "cover": cover[0] if cover else "unmodified",
                "input_mm": site.input_depth_mm,
                "bed_mm_h": site.bed_mm_h,
                "identical_except_depth": int(u[1:] == l[1:]),
                "raw_upper": u[2],
                "raw_lower": l[2],
                "upper": x[2],
                "lower": y[2],
                "upper_ratio": x[3],
                "lower_ratio": y[3],
            }


if __name__ == "__main__":
    w, project, dest = map(Path, sys.argv[1:])
    df = pd.DataFrame(inventory(w / "P25/full/distributed/runs", project))
    assert len(df) == 2335
    df.to_csv(dest / "inputs.csv", index=False, float_format="%.12g")
    for label, frame in df.groupby(["identical_except_depth", df.lower > df.upper]):
        print(
            label,
            len(frame),
            frame.area_m2.sum(),
            frame.area_m2.sum() / df.area_m2.sum(),
        )
