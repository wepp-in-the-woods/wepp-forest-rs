"""Flat-surface solar geometry for the six-airport and five-minute checks."""

from hashlib import sha256
from urllib.request import urlopen

import netCDF4 as nc
import numpy as np
import pandas as pd


def geometry(lat, doy):
    # FAO-56 equations 21, 23, 24, 25 and 34. Radiation in MJ/m²/day.
    phi = np.radians(lat)
    angle = 2 * np.pi * doy / 365
    declination = 0.409 * np.sin(angle - 1.39)
    distance = 1 + 0.033 * np.cos(angle)
    sunset = np.arccos(-np.tan(phi) * np.tan(declination))
    radiation = (
        1440
        / np.pi
        * 0.0820
        * distance
        * (
            sunset * np.sin(phi) * np.sin(declination)
            + np.cos(phi) * np.cos(declination) * np.sin(sunset)
        )
    )
    assert (radiation > 0).all()
    return 24 * sunset / np.pi, radiation


def fetch(path, url):
    if not path.exists():
        with urlopen(url, timeout=180) as source:
            content = source.read()
        path.write_bytes(content)
    return sha256(path.read_bytes()).hexdigest()


FIELD = "daily_mean_shortwave_radiation_at_surface"


def shortwave(tmp, site, lat, lon):
    url = (
        "https://thredds.northwestknowledge.net/thredds/ncss/grid/agg_met_srad_1979_CurrentYear_CONUS.nc"
        f"?var={FIELD}&west={lon - 0.05:.4f}&east={lon + 0.05:.4f}&south={lat - 0.05:.4f}&north={lat + 0.05:.4f}"
        "&time_start=2015-01-01T00%3A00%3A00Z&time_end=2025-12-31T00%3A00%3A00Z&accept=netcdf"
    )
    path = tmp / f"{site}.nc"
    fetch(path, url)
    with nc.Dataset(path) as d:
        dates = pd.to_datetime(d["day"][:].data, unit="D", origin="1900-01-01")
        assert dates.equals(pd.date_range("2015-01-01", "2025-12-31"))
        i = np.argmin(abs(d["lat"][:] - lat))
        j = np.argmin(abs(d["lon"][:] - lon))
        assert d[FIELD].units == "W m-2"
        sw = d[FIELD][:, i, j]
        assert not np.ma.getmaskarray(sw).any() and (sw >= 0).all()
        # Hash the selected series, independent of server-side NetCDF metadata.
        print(
            site,
            d["lat"][i],
            d["lon"][j],
            sha256(sw.astype("<f8").tobytes()).hexdigest(),
        )
        return pd.Series(sw.data, index=dates) * 0.0864
