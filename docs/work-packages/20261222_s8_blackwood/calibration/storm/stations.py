"""Manual NRCS AWDB retrieval and midnight-to-midnight comparisons at Blackwood."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/"
STATIONS = "848:CA:SNTL,809:CA:SNTL,724:CA:SNTL,784:CA:SNTL"
EVENTS = ("1997-01-01", "2005-12-31", "2017-01-08", "2018-04-07", "1982-02-16")


def get(cache, manifest, name, **params):
    url = (
        BASE
        + ("stations" if name == "metadata" else "data")
        + "?"
        + urlencode({"stationTriplets": STATIONS, **params})
    )
    path = cache / (name + ".json")
    if not path.exists():
        data = subprocess.check_output(
            ["curl", "-fsSL", "--retry", "3", "--max-time", "45", url]
        )
        assert len(json.loads(data)) == 4
        path.write_bytes(data)
    blob = path.read_bytes()
    manifest.append(
        {"file": path.name, "sha256": hashlib.sha256(blob).hexdigest(), "url": url}
    )
    return json.loads(blob)


def run(cache, out):
    manifest = []
    meta = get(
        cache,
        manifest,
        "metadata",
        returnForecastPointMetadata="false",
        returnStationElements="false",
    )
    assert all(r["dataTimeZone"] == -8 for r in meta)
    info = pd.DataFrame(meta).set_index("stationTriplet")
    info[["name", "latitude", "longitude", "elevation", "dataTimeZone"]].to_csv(
        out / "sites.csv"
    )
    reference = pd.read_csv(HERE.parent / "snow.csv").set_index("date")
    points = []
    totals = []
    for center in EVENTS:
        d = pd.Timestamp(center)
        start = d - pd.Timedelta(days=3)
        end = d + pd.Timedelta(days=4)
        data = get(
            cache,
            manifest,
            center + "HOURLY",
            elements="PREC,WTEQ,TOBS",
            duration="HOURLY",
            beginDate=start.date(),
            endDate=end.date(),
        )
        for r in data:
            code = r["stationTriplet"]
            station = int(code.split(":")[0])
            series = {}
            for e in r["data"]:
                spec = e["stationElement"]
                k = spec["elementCode"]
                if k not in ("PREC", "WTEQ"):
                    continue
                assert spec["storedUnitCode"] == "in" and k not in series
                series[k] = {
                    pd.Timestamp(v["date"]): v.get("value") for v in e["values"]
                }
            table = pd.DataFrame(series).sort_index().loc[start:end]
            assert len(table.loc[table.index.hour == 0].dropna()) == 8
            rows = table.rename(columns={"PREC": "prec_in", "WTEQ": "swe_in"}).assign(
                station=station, event=center
            )
            points.append(rows)
            if center == "1997-01-01" and station == 848:
                ticks = pd.date_range(d, periods=9, freq="6h")
                assert table.PREC.loc[ticks].diff().iloc[1:].mul(10).round(
                    8
                ).tolist() == [26, 26, 20, 18, 17, 14, 5, 4]
            for period, left, right in [
                ("day", d, d + pd.Timedelta(days=1)),
                ("week", start, end),
            ]:
                diff = (table.loc[right] - table.loc[left]) * 25.4
                sim = reference.loc[center]
                p = sim[period + "_p"]
                delta = sim[period + "_s7_delta"]
                totals.append(
                    {
                        "event": center,
                        "period": period,
                        "station": station,
                        "elevation_ft": info.at[code, "elevation"],
                        "precip_mm": diff.PREC,
                        "swe_change_mm": diff.WTEQ,
                        "p_less_swe_change_mm": diff.PREC - diff.WTEQ,
                        "s7_precip_mm": p,
                        "s7_swe_change_mm": delta,
                        "s7_p_less_swe_change_mm": p - delta,
                        "precip_readings": table.PREC.loc[left:right].count(),
                        "negative_steps": int(
                            (table.PREC.loc[left:right].diff() < 0).sum()
                        ),
                    }
                )
    pd.DataFrame(manifest).to_csv(out / "sources.csv", index=False)
    pd.concat(points).to_csv(out / "samples.csv", index_label="time")
    pd.DataFrame(totals).to_csv(out / "storage.csv", float_format="%.4f", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    a = parser.parse_args()
    run(a.cache, a.out)
