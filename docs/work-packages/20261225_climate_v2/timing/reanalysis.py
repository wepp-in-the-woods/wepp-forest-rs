"""Fetch the ERA5-Land comparator, retaining the raw response in scratch."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import pandas as pd


def hourly(tmp, site):
    point = pd.read_csv(tmp / f"{site}.csv", nrows=1).iloc[0]
    params = dict(
        latitude=point.lat,
        longitude=point.lon,
        start_date="2021-01-01",
        end_date="2026-01-01",
        hourly="temperature_2m",
        models="era5_land",
        timezone="GMT",
        elevation="nan",
        cell_selection="nearest",
    )
    path = tmp / f"{site}-era5-land.json"
    if not path.exists():
        url = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(params)
        with urlopen(url, timeout=120) as response:
            path.write_bytes(response.read())
    data = json.loads(path.read_bytes())
    assert (
        data["utc_offset_seconds"] == 0
        and data["hourly_units"]["temperature_2m"] == "°C"
    )
    hours = pd.date_range(
        params["start_date"], "2026-01-02", inclusive="left", freq="h"
    )
    assert pd.to_datetime(data["hourly"]["time"]).equals(hours)
    values = np.asarray(data["hourly"]["temperature_2m"], dtype="<f8")
    assert np.isfinite(values).all()
    print(
        site,
        point.lat,
        point.lon,
        data["latitude"],
        data["longitude"],
        sha256(values).hexdigest(),
        flush=True,
    )
    return pd.Series(values, index=hours)


if __name__ == "__main__":
    for station in "TVL RNO MFR BZN SLC BTV".split():
        hourly(Path(sys.argv[1]), station)
