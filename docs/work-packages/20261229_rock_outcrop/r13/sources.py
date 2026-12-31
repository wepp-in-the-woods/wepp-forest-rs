"""Prepare measured daily sources at the four sentinel hills."""

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import netcdf_file

x = Path(os.environ["X"])
project = Path("/wc1/runs/gr/graceful-ratification")
base = x / "weather"
base.mkdir(exist_ok=True)
terrain = pd.read_parquet(project / "watershed/hillslopes.parquet").set_index("wepp_id")
grid = Path(os.environ["GRID"])
prism = Path(os.environ["PRISM"])
days = pd.date_range("1980-01-01", "2025-12-31")


def fetch(i, lat, lon):
    target = base / f"{i}.csv"
    if not target.exists():
        years = ",".join(map(str, range(1980, 2026)))
        url = f"https://daymet.ornl.gov/single-pixel/api/data?lat={lat:.6f}&lon={lon:.6f}&year={years}"
        tmp = target.with_suffix(".tmp")
        subprocess.run(["curl", "--retry", "3", "-fsSL", url, "-o", tmp], check=True)
        tmp.rename(target)
    raw = pd.read_csv(target, skiprows=6)
    assert len(raw) == 365 * 46
    idx = pd.to_datetime(raw.year.astype(str), format="%Y") + pd.to_timedelta(
        raw.yday - 1, unit="D"
    )
    assert np.array_equal(idx, days[days.day_of_year < 366])
    r = raw.set_index(idx).reindex(days).ffill(limit=1)
    return {
        "precip_mm": r["prcp (mm/day)"] * 1.2,
        "tmin_c": r["tmin (deg c)"],
        "tmax_c": r["tmax (deg c)"],
        "vp_pa": r["vp (Pa)"],
        "solar_langley_day": r["srad (W/m^2)"] * r["dayl (s)"] / 41840,
    }


def met(lat, lon):
    fields = {}
    for key in ["pr", "tmmn", "tmmx", "rmin", "rmax", "th", "vs", "srad"]:
        with netcdf_file(grid / f"{key}.nc", mmap=False) as nc:
            v = nc.variables
            assert np.array_equal(
                pd.Timestamp("1900-01-01")
                + pd.to_timedelta(v["day"][:].astype(int), unit="D"),
                days,
            )
            row, col = [
                np.abs(v[name][:] - value).argmin()
                for name, value in [("lat", lat), ("lon", lon)]
            ]
            (field,) = [a for a in v.values() if len(a.shape) == 3]
            raw = field[:, row, col]
            assert not (raw == field._FillValue).any()
            if getattr(field, "_Unsigned", b"") == b"true":
                raw = raw.astype(np.uint16)
            fields[key] = raw.astype(float) * getattr(
                field, "scale_factor", 1
            ) + getattr(field, "add_offset", 0)
            print(key, field.units, min(fields[key]), max(fields[key]))
    d = fields
    return {
        "precip_mm": d["pr"] * 1.2,
        "tmin_c": d["tmmn"] - 273.15,
        "tmax_c": d["tmmx"] - 273.15,
        "rhmin_pct": d["rmin"],
        "rhmax_pct": d["rmax"],
        "wind_velocity_m_s": d["vs"],
        "wind_direction_deg": d["th"],
        "solar_langley_day": d["srad"] * 86400 / 41840,
    }


def save(i, src, dates, cols):
    df = pd.DataFrame(
        dict(
            date=dates.date,
            source_observed=(dates.day_of_year < 366 if src == "Daymet" else True),
            **cols,
        )
    )
    assert df.notna().all().all()
    print(i, src, len(df), (df.tmin_c > df.tmax_c).sum())
    df.to_parquet(base / f"{i}-{src}.parquet", index=False)


shutil.copyfile(project / "climate/ca048758.par", base / "station.par")
for i in [381, 591, 581, 549]:
    lat, lon = terrain.loc[i, ["centroid_lat", "centroid_lon"]]
    assert (round(lat, 1), round(lon, 1)) == (39.1, -120.2)
    save(i, "Daymet", days, fetch(i, lat, lon))
    save(i, "gridMET", days, met(lat, lon))
    p = pd.read_parquet(prism / f"p{i}.prn.parquet")
    assert np.array_equal(p.date, days[366:])
    np.testing.assert_allclose(p.ppt_x120, p.ppt * 1.2)
    save(
        i,
        "PRISM",
        days[366:],
        {
            "precip_mm": p.ppt_x120,
            "tmin_c": p.tmin,
            "tmax_c": p.tmax,
            "tdew_c": p.tdmean,
            "vpdmin": p.vpdmin,
            "vpdmax": p.vpdmax,
            "solar_langley_day": p.soltotal * 1e6 / 41840,
            "wind_velocity_m_s": p.wind,
            "wind_direction_deg": p.direction,
        },
    )
