"""Optional source audit. Freeze station inputs separately from the offline replay."""

from pathlib import Path
import sys, json
from urllib.request import urlopen
import netCDF4 as nc
import pandas as pd
import numpy as np
from run import SITES, DATES, sha, HERE

FIELDS = dict(
    pr="precipitation_amount",
    tmmn="daily_minimum_temperature",
    tmmx="daily_maximum_temperature",
    srad="daily_mean_shortwave_radiation_at_surface",
    vs="daily_mean_wind_speed",
    th="daily_mean_wind_direction",
    rmin="daily_minimum_relative_humidity",
    rmax="daily_maximum_relative_humidity",
)


def grid(cache):
    data = {site: pd.DataFrame(index=DATES) for site in SITES.index}
    for key, field in FIELDS.items():
        path = cache / f"{key}.nc"
        if not path.exists():
            url = f"https://thredds.northwestknowledge.net/thredds/ncss/grid/agg_met_{key}_1979_CurrentYear_CONUS.nc?var={field}&west=-120.30&east=-120.09&south=38.97&north=39.22&time_start=1980-01-01T00%3A00%3A00Z&time_end=2025-12-31T00%3A00%3A00Z&accept=netcdf"
            with urlopen(url, timeout=180) as res:
                path.write_bytes(res.read())
        with nc.Dataset(path) as ds:
            t = ds["day"]
            assert pd.DatetimeIndex(
                nc.num2date(t[:], t.units, only_use_cftime_datetimes=False)
            ).equals(DATES)
            for site, s in SITES.iterrows():
                i, j = [
                    np.argmin(abs(ds[k][:] - v))
                    for k, v in [("lat", s.latitude), ("lon", s.longitude)]
                ]
                a = ds[field][:, i, j]
                assert not np.ma.getmaskarray(a).any()
                data[site][key] = a.astype(float)
                if key == "pr":
                    print(site, ds["lat"][i], ds["lon"][j])
    return data


def freeze(work, target, site, s, df):
    file = work / f"{site}.json"
    if not file.exists():
        url = f"https://archive-api.open-meteo.com/v1/archive?latitude={s.latitude}&longitude={s.longitude}&start_date=1980-01-01&end_date=2026-01-01&hourly=temperature_2m&models=era5_land&timezone=GMT&elevation=nan&cell_selection=nearest"
        with urlopen(url, timeout=180) as res:
            file.write_bytes(res.read())
    data = json.loads(file.read_bytes())
    assert (
        data["utc_offset_seconds"] == 0
        and data["hourly_units"]["temperature_2m"] == "°C"
    )
    h = data["hourly"]
    assert pd.to_datetime(h["time"]).equals(
        pd.date_range("1980-01-01", "2026-01-02", freq="h", inclusive="left")
    )
    cut = slice(8, 8 + 24 * len(DATES))
    x = np.asarray(h["temperature_2m"][cut], dtype="<f8")
    assert np.isfinite(x).all() and (np.ptp(x.reshape(-1, 24), axis=1) > 0).all()

    raw = df.to_csv(float_format="%.12g").encode()
    assert sha(raw) in (HERE / "gridmet.sha256").read_text()
    assert sha(x.tobytes()) in (HERE / "climate.txt").read_text()
    np.savez_compressed(
        target / f"{site}.npz",
        pixel_csv=np.frombuffer(raw, dtype="u1"),
        air_c=x,
        lat=data["latitude"],
        lon=data["longitude"],
    )


if __name__ == "__main__":
    cache, work, target = map(Path, sys.argv[1:])
    for d in cache, work, target:
        d.mkdir(parents=True, exist_ok=True)
    for site, df in grid(cache).items():
        freeze(work, target, site, SITES.loc[site], df)
