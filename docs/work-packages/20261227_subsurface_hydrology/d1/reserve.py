"""Freeze physical holdouts without opening model results or scoring gauges."""

import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
index = here.parents[1] / "20261212_watershed_validation/networks.csv"
gages = json.loads(Path("/workdir/usgs_gage_locations.geojson").read_bytes())[
    "features"
]
with index.open() as stream:
    inventory = {r["project"]: r for r in csv.DictReader(stream)}
with (Path(sys.argv[1]) / "reserve.csv").open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "site",
            "hills",
            "first",
            "last",
            "days",
            "cold_precip_share_h1",
            "nearest_inventory_km",
            "outlet_lon",
            "outlet_lat",
            "deck_sha256",
        ]
    )
    for name in ["barred-pro", "clogging-starch"]:
        site = inventory[name]
        home = Path("/wc1/runs") / name[:2] / name
        x, y = json.loads(
            re.search(
                r'"actual_loc".*?(\[.*?\])', (home / "watershed.nodb").read_text()
            )[1]
        )

        def distance(g, x=x, y=y):
            lon, lat = g["geometry"]["coordinates"][:2]
            return math.hypot((lon - x) * math.cos(math.radians(y)), lat - y) * 111

        closest = min(map(distance, gages))
        folder = home / "wepp/runs"
        digest = hashlib.sha256()
        for path in sorted(folder.iterdir()):
            if path.suffix in {
                ".run",
                ".man",
                ".slp",
                ".cli",
                ".sol",
                ".txt",
                ".chn",
                ".inp",
                ".str",
                ".imp",
            }:
                digest.update(
                    path.name.encode()
                    + b"\0"
                    + hashlib.sha256(path.read_bytes()).digest()
                )
        values = np.loadtxt(folder / "p1.cli", skiprows=15)
        assert len(values) == int(site["days"])
        wet = values[:, 3]
        cold = wet[(values[:, 7] + values[:, 8]) <= 0].sum() / wet.sum()
        writer.writerow(
            [
                name,
                site["hills"],
                int(values[0, 2]),
                int(values[-1, 2]),
                len(wet),
                cold,
                closest,
                x,
                y,
                digest.hexdigest(),
            ]
        )
