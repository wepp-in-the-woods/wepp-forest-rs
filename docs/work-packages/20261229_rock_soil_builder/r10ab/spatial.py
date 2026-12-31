"""Read-only October GeoPackage. One real boundary sample per CONUS survey prefix."""

import argparse
import collections
import csv
import json
import sqlite3
from pathlib import Path

from pyproj import Transformer
from shapely import from_wkb, get_parts, intersects, make_valid, union_all
from shapely.geometry import box
from shapely.ops import transform

STATES = {
    "AL",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
}
TO_M = Transformer.from_crs(4326, 5070, always_xy=True).transform
TO_DEG = Transformer.from_crs(5070, 4326, always_xy=True).transform


def geometry(blob):
    header = 8 + (0, 32, 48, 48, 64)[(blob[3] >> 1) & 7]
    return from_wkb(blob[header:])


def sample(db, state, key):
    if isinstance(key, tuple):
        lon, lat = key
    else:
        blob = db.execute(
            "SELECT shape FROM mupolygon WHERE mukey=? ORDER BY objectid LIMIT 1",
            (key,),
        ).fetchone()[0]
        lon, lat = geometry(blob).geoms[0].exterior.coords[0][:2]
    x, y = TO_M(lon, lat)
    tile = box(x - 150, y - 150, x + 150, y + 150)
    west, south, east, north = transform(TO_DEG, tile).bounds
    window = box(west, south, east, north)
    query = """SELECT m.mukey,m.shape FROM rtree_mupolygon_shape r CROSS JOIN mupolygon m
             ON m.objectid=r.id WHERE r.minx<=? AND r.maxx>=? AND r.miny<=? AND r.maxy>=?
             ORDER BY m.objectid"""
    weights = collections.Counter()
    remain = tile
    for k, raw in db.execute(query, (east, west, north, south)):
        parts = get_parts(geometry(raw))
        nearby = parts[intersects(window, parts)]
        if not len(nearby):
            continue
        geom = transform(TO_M, union_all(nearby))
        if not geom.is_valid:
            geom = make_valid(geom)
        intersection = remain.intersection(geom)
        if intersection.area > 0:
            weights[str(k)] += intersection.area
            remain = remain.difference(geom)
        if remain.is_empty:
            break
    return {
        "label": state,
        "anchor": key,
        "lon": lon,
        "lat": lat,
        "area": tile.area,
        "weights": dict(weights),
    }


def main(source, out):
    db = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    counts = dict(db.execute("SELECT mukey,count(*) FROM mupolygon GROUP BY mukey"))
    anchors = {}
    with (out / "support.csv").open("w") as stream:
        w = csv.writer(stream)
        w.writerow(["mukey", "survey", "acres", "polygons"])
        for k, code, acres in db.execute(
            "SELECT mukey,areasymbol,muacres FROM mapunit JOIN legend USING(lkey) ORDER BY mukey"
        ):
            polygons = counts.pop(k, 0)
            w.writerow([k, code, acres, polygons])
            if code[:2] in STATES and polygons:
                anchors.setdefault(code[:2], k)
    assert not counts and anchors.keys() == STATES
    cases = [sample(db, state, key) for state, key in sorted(anchors.items())]
    cases.append(sample(db, "northern edge", (-112.0, 49.0)))
    cases.extend(
        [
            {
                "label": "mixed",
                "area": 100.0,
                "weights": {"61829": 40.0, "61859": 40.0},
            },
            {"label": "unmapped", "area": 100.0, "weights": {}},
            {"label": "R10", "area": 100.0, "weights": {"61857": 75.0, "61825": 25.0}},
        ]
    )
    for k in (61718, 61829, 61859, 1652136, 464804, 1689919, 49315, 52232):
        cases.append({"label": str(k), "area": 100.0, "weights": {str(k): 100.0}})
    (out / "footprints.json").write_text(
        json.dumps(cases, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    main(a.source, a.out)
