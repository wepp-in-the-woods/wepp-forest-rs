"""S13 site geometry, regional context and Ward subdaily comparisons."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from compare import CODES, DATA, DATES, PAIRS, S8, TICK, observations, series


def inventory():
    hills = pd.read_csv(DATA / "hills.csv", index_col="wepp_id")
    sites = pd.read_csv(S8 / "storm/sites.csv")
    sites.index = sites.stationTriplet.str[:3].astype(int)
    # station.json from the same cache as CSS observations, see css.py.
    sites.loc[428] = ["428:CA:SNTL", "CSS Lab", 39.32565, -120.36807, 6890.0, -8.0]
    for site, hill in PAIRS:
        a = sites.loc[site]
        h = hills.loc[hill]
        lat, lon, y, x = np.radians(
            [a.latitude, a.longitude, h.centroid_lat, h.centroid_lon]
        )
        half = (
            np.sin((lat - y) / 2) ** 2
            + np.cos(lat) * np.cos(y) * np.sin((lon - x) / 2) ** 2
        )
        z = observations(site).loc[DATES]
        cols = ["obs_p", "obs_swe", "obs_depth", "obs_low", "obs_high"]
        row = {
            "site": site,
            "name": a["name"],
            "station_m": a.elevation * 0.3048,
            "hill": hill,
            "hill_m": h.elevation,
            "aspect": h.aspect,
            "km": 2 * 6371 * np.arcsin(np.sqrt(half)),
        }
        for flag, col in zip(CODES, cols):
            row[flag + "_missing"] = z[col].isna().sum()
            row[flag + "_edited"] = z[flag].str.startswith("E/").sum()
        yield dict(**row, decreases=z.p_down.sum(), gain_gt_p=z.gain_gt_p.sum())


def wet_hours():
    obs = observations(848)
    for date in ["1996-12-29", "2014-11-27"]:
        raw = series(DATA / f"observations/848-{date}.json.gz")
        z = raw.PREC.value.dropna().to_frame("end_in").rename_axis("time")
        z["start"] = z.index.to_series().shift()
        z["hours"] = z.index.to_series().diff() / pd.Timedelta(hours=1)
        z["p"] = z.end_in.mul(10).diff() * TICK
        z["temp_c"] = (raw.TOBS.value - 32) / 1.8
        z["p_flags"] = raw.PREC.qcFlag.shift() + "/" + raw.PREC.qcFlag
        z["temp_flag"] = raw.TOBS.qcFlag
        z["swe"] = raw.WTEQ.value * 25.4
        z["swe_flag"] = raw.WTEQ.qcFlag
        z["date"] = (z.index - pd.Timedelta(seconds=1)).normalize()
        midnight = z.iloc[1:][z.index[1:].hour == 0]
        np.testing.assert_allclose(midnight.swe, obs.loc[midnight.date, "obs_swe"])
        for d, day in z.iloc[1:].groupby("date"):
            np.testing.assert_allclose(day.p.sum(), obs.loc[d, "obs_p"])
        yield z.iloc[1:].reset_index(names="end")


def regional():
    # Only describe reports at observed air temperatures. No calendar join or model run.
    met = pd.read_csv(DATA.parent / "precip_phase_observed/tahoe.csv")
    assert (met.Snow_Phase + met.Rain_Phase == 1).all()
    for site, z in met.groupby("Station_ID"):
        for label, part in z.groupby(
            pd.cut(
                z.Air_Temp,
                [-np.inf, -1.5, 0, np.inf],
                labels=["<=-1.5", "(-1.5,0]", ">0"],
            ),
            observed=True,
        ):
            yield {
                "site": site,
                "temp_c": label,
                "snow": part.Snow_Phase.sum(),
                "rain": part.Rain_Phase.sum(),
                "reports": len(part),
                "dewpoint": part.Dewpoint.count(),
                "rh": part.RH.count(),
                "grid_pressure": part.gridded_data_pres.count(),
            }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, data in [
        ("inventory", pd.DataFrame(inventory())),
        ("ward", pd.concat(wet_hours())),
        ("regional", pd.DataFrame(regional())),
    ]:
        data.to_csv(out / f"{name}.csv", index=False, float_format="%.10g")
