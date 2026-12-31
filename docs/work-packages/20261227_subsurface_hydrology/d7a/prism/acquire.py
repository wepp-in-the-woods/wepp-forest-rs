"""Archive PRISM 800 m daily observations at the project's native cells."""

import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import pandas as pd

PROJECT = Path("/wc1/runs/gr/graceful-ratification")
URL = "https://prism.oregonstate.edu/explorer/"
FIELDS = "ppt tmin tmax tdmean vpdmin vpdmax soltotal"
# WEPPpy climates/prism/_bulk_protocol.py native US grid, NAD83.
X, Y, STEP = -125.02083333333351, 49.9374999999995, 0.008333333333


def mapping():
    h = (
        pd.read_parquet(PROJECT / "watershed/hillslopes.parquet")
        .set_index("wepp_id")
        .sort_index()
    )
    assert h.index.tolist() == list(range(1, 602))
    lon, lat = json.loads((PROJECT / "watershed.nodb").read_text())["py/state"][
        "_centroid"
    ]["py/tuple"]
    h.loc[0, ["centroid_lon", "centroid_lat", "area", "topaz_id"]] = [lon, lat, 0, 0]
    # WGS84 to NAD83 here is the zero-shift operation.
    h["col"] = np.floor((h.centroid_lon - X) / STEP).astype(int)
    h["row"] = np.floor((Y - h.centroid_lat) / STEP).astype(int)
    h["lon"] = X + (h.col + 0.5) * STEP
    h["lat"] = Y - (h.row + 0.5) * STEP
    h["cell"] = "r" + h.row.astype(str) + "c" + h.col.astype(str)
    return h.sort_index()[
        [
            "topaz_id",
            "area",
            "centroid_lon",
            "centroid_lat",
            "row",
            "col",
            "lon",
            "lat",
            "cell",
        ]
    ]


def request(params):
    with urlopen(
        URL + "dataexplorer/rpc.php", urlencode(params).encode(), timeout=180
    ) as r:
        reply = json.load(r)
    if reply.get("errors"):
        raise RuntimeError(str(reply)[:450])
    return reply


def download(root, cells, first, last):
    dest = root / f"{first}-{last}.csv"
    if dest.exists():
        return
    params = dict(
        call="pp/daily_timeseries_mp",
        proc="gridserv",
        spares="800m",
        interp="0",
        stats=FIELDS,
        units="si",
        range="daily",
        start=f"{first}0101",
        end=f"{last}1231",
        names="|".join(cells.cell),
        lons="|".join(f"{x:.10f}" for x in cells.lon),
        lats="|".join(f"{x:.10f}" for x in cells.lat),
    )
    dest.with_suffix(".json").write_text(json.dumps(params, indent=2))
    reply = request(params)
    ticket = reply.get("gricket")
    for _ in range(120):
        if "result" in reply:
            break
        time.sleep(5)
        reply = request(dict(call="pp/checkup", proc="gridserv", gricket=ticket))
    path = reply["result"]["csv"]
    assert re.fullmatch(r"[a-zA-Z0-9_./-]+\.csv", path) and ".." not in path
    with urlopen(URL + "tmp/" + path, timeout=180) as r:
        data = r.read()
    assert (
        data.count(b"\n")
        >= len(cells) * len(pd.date_range(f"{first}-01-01", f"{last}-12-31")) - 1
    )
    dest.write_bytes(data)
    print(dest, len(data), flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]) / "raw"
    root.mkdir(parents=True, exist_ok=True)
    locations = mapping()
    locations.to_csv(root / "locations.csv")
    cells = locations.drop_duplicates("cell").sort_values("cell")
    print("Native cells", len(cells), flush=True)
    for year in range(1981, 2026, 5):
        download(root, cells, year, year + 4)
