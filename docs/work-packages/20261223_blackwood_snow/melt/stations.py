"""Freeze the hourly observations needed for the existing Blackwood dry intervals."""

import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
EVENTS = HERE.parent / "surface/events.csv"
API = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
SITES = [848, 809, 724, 784]


def spells():
    e = pd.read_csv(EVENTS, parse_dates=["start", "end"])
    e["first"] = e.start + pd.to_timedelta(e.gains, unit="D")
    e["stop"] = e.end + pd.Timedelta(days=1)
    assert ((e.stop - e["first"]).dt.days == e.dry_days).all()
    return e


def acquire(folder):
    folder.mkdir(exist_ok=True, parents=True)
    sources = []
    for year, g in spells().groupby("year"):
        start = g["first"].min().date()
        end = g.stop.max().date()
        stations = ",".join(f"{s}:CA:SNTL" for s in SITES)
        url = f"{API}?stationTriplets={stations}&elements=TOBS,WTEQ&duration=HOURLY&beginDate={start}&endDate={end}&returnFlags=true"
        path = folder / f"{year}.json"
        if not path.exists():
            data = subprocess.check_output(
                ["curl", "-fsSL", "--retry", "2", "--max-time", "90", url]
            )
            assert isinstance(json.loads(data), list)
            path.write_bytes(data)
        data = path.read_bytes()
        print(year, len(data), flush=True)
        sources.append(
            {
                "year": year,
                "url": url,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    pd.DataFrame(sources).to_csv(HERE / "sources.csv", index=False)


def freeze(folder):
    rows = []
    for year, g in spells().groupby("year"):
        data = json.loads((folder / f"{year}.json").read_bytes())
        for site, group in g.groupby("site"):
            triplet = f"{site}:CA:SNTL"
            items = next(s["data"] for s in data if s["stationTriplet"] == triplet)
            cols = []
            for code, unit in [("WTEQ", "in"), ("TOBS", "degF")]:
                item = next(
                    v for v in items if v["stationElement"]["elementCode"] == code
                )
                meta = item["stationElement"]
                assert (
                    meta["storedUnitCode"] == unit and meta["durationName"] == "HOURLY"
                )
                df = pd.DataFrame(item["values"]).set_index("date")
                df.index = pd.to_datetime(df.index)
                assert df.index.is_unique
                cols.append(
                    df.reindex(columns=["value", "qcFlag", "qaFlag"]).rename(
                        columns={
                            "value": code,
                            "qcFlag": code + "_qc",
                            "qaFlag": code + "_qa",
                        }
                    )
                )
            stations = pd.concat(cols, axis=1, sort=True)
            for e in group.itertuples():
                index = pd.date_range(e.first, e.stop, freq="h")
                block = stations.reindex(index).copy()
                block["site"] = site
                block["event"] = e.event
                rows.append(block)
    result = pd.concat(rows).rename_axis("time").reset_index()
    payload = result.to_csv(index=False, float_format="%.10g").encode()
    (HERE / "hourly.csv.gz").write_bytes(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    acquire(root)
    freeze(root)
