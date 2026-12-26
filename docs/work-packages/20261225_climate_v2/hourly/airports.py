"""Paired daily and embedded air, complete 2021–25 files, observed wet-hour scoring."""

import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / x) for x in ("humidity", "timing", "solar")]
from evaluate import inputs, complete, sat, SITES
from reanalysis import hourly
from paired import compare

DATES = pd.date_range("2021-01-01", "2025-12-31")


def prepare(cache, job, site, offset):
    hashes = {
        row.split()[0]: row.split()[1]
        for row in (ROOT / "solar/air_inputs.txt").read_text().splitlines()[::2]
    }
    assert (
        hashlib.sha256((cache / f"{site}.csv").read_bytes()).hexdigest() == hashes[site]
    )
    raw, _ = inputs(cache, site)
    obs, d = complete(raw, offset)
    d["rain"] = obs.p01m.fillna(0).groupby(obs.day).sum()
    d["dew"] = obs.dwpc.groupby(obs.day).mean()
    d["rmin"] = 100 * ((sat(d.tmax) - d.vpdmax) / sat(d.tmax))
    d["rmax"] = 100 * ((sat(d.tmin) - d.vpdmin) / sat(d.tmin))
    d["neighbors"] = d.tmin.shift(freq="1D").notna() & d.tmin.shift(freq="-1D").notna()
    d = d.reindex(DATES)
    valid = d.rmin.le(d.rmax) & d.rmin.gt(0) & d.rmax.le(100)
    d.loc[~valid, ["rmin", "rmax"]] = np.nan
    # The synthetic full calendar supplies continuous boundary conditions only.
    # Exclude all repaired days and require complete temperature neighbors.
    table = {
        "date": DATES.date,
        "eligible": valid.to_numpy(),
        "rain": d.rain.fillna(0).to_numpy(),
    }
    for k in ["tmin", "tmax", "rmin", "rmax", "dew"]:
        table[k] = d[k].interpolate(limit_direction="both").to_numpy()
    pq.write_table(pa.table(table), job / "daily.parquet")
    donor = hourly(cache, site)
    digest = hashlib.sha256(donor.to_numpy(dtype="<f8").tobytes()).hexdigest()
    assert any(
        row.startswith(site + " ") and row.endswith(digest)
        for row in (ROOT / "timing/era5.txt").read_text().splitlines()
    )
    utc = pd.date_range(DATES[0], periods=24 * len(DATES), freq="h") - pd.Timedelta(
        hours=offset
    )
    x = donor.loc[utc].to_numpy()
    assert np.ptp(x.reshape(-1, 24), axis=1).min() > 0
    pq.write_table(
        pa.table({"utc": utc.tz_localize("UTC"), "air": x}), job / "hourly.parquet"
    )
    keep = valid & d.neighbors.eq(True)
    return obs[obs.day.isin(DATES[keep])].copy(), keep


def generate(cl, job, obs, site, offset, method):
    is_hourly = method == "embedded"
    profile = "observed_hourly_parquet_v1" if is_hourly else "observed_parquet_v1"
    extra = (
        f"""  hourly:
    parquet: hourly.parquet
    source: era5_land
    timestamp_utc: utc
    utc_offset_minutes: {60 * offset}
    air_temperature: {{column: air, unit: degC}}
    method: bounded_smooth_v1
"""
        if is_hourly
        else ""
    )
    (job / "inp.yaml").write_text(f"""cligen_runspec: 1
station: {{par: station.par}}
mode: observed
generation_profile: {profile}
observed:
  location: {{latitude_deg: {obs.lat.iloc[0]}, longitude_deg: {obs.lon.iloc[0]}, elevation_m: 0.0}}
  parquet: daily.parquet
  source: {site}
  calendar: masked_gregorian_v1
  humidity: melodist_h4_v1
  columns:
    date: date
    source_observed: eligible
    precip_mm: rain
    tmax_c: tmax
    tmin_c: tmin
    tdew_c: dew
    rhmin_pct: rmin
    rhmax_pct: rmax
{extra}output: {{cli: {method}.cli, parquet: {method}.cli.parquet}}
""")
    subprocess.run(
        [cl / "target/debug/cligen", "run", "inp.yaml"],
        cwd=job,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    file = job / f"{method}.cli.parquet"
    values = np.loadtxt(
        io.BytesIO(subprocess.check_output([job.parent / "air", file])), delimiter=","
    ).reshape(len(DATES), 24, 3)
    table = pq.read_table(file)
    assert np.array_equal(
        values[:, :, 2].astype(bool),
        np.repeat(table["source_observed"].to_numpy()[:, None], 24, axis=1),
    )
    if is_hourly:
        np.testing.assert_array_equal(
            values[:, :, 0], np.array(table["hourly_air_c"].to_pylist()).astype("f4")
        )
    print(site, method, hashlib.sha256(file.read_bytes()).hexdigest(), flush=True)
    return table, values


def paired(cache, work, cl, site, offset):
    job = work / site
    job.mkdir()
    shutil.copyfile(cl / "fixtures/mt-wilson-ca/ca046006.par", job / "station.par")
    obs, keep = prepare(cache, job, site, offset)
    assert np.array_equal(obs.day.to_numpy(), np.repeat(DATES[keep], 24))
    old = None
    for name in ["daily", "embedded"]:
        table, values = generate(cl, job, obs, site, offset, name)
        if old is not None:
            for col in old.column_names:
                if col not in ("generation_profile", "run_id"):
                    assert old[col].equals(table[col]), col
        old = table
        data = values[keep.to_numpy()].reshape(-1, 3)
        assert data[:, 2].all()
        obs[name], obs[name + "_snow"] = data[:, 0], data[:, 1]
    return obs


def energy(v):
    arr = v.to_numpy().reshape(-1, 24)
    return np.maximum(-arr, 0).sum(1), np.maximum(arr, 0).sum(1)


def scores(x):
    result = []
    seasons = []
    for code, b in [("ALL", x), *x.groupby("station")]:
        wet = b[b.p01m.gt(0) & b.tmpc.between(-3, 5)]
        reports = wet.dropna(subset=["phase"])
        for name in ["daily", "embedded"]:
            predicted = reports[name + "_snow"].ge(0.5)

            f, t = energy(b[name])
            fr, tr = energy(b.tmpc)
            hit = predicted.eq(reports.phase)
            # Separate spring exposure from the annual degree-hour score.
            for season, months in [("DJF", [12, 1, 2]), ("MAM", [3, 4, 5])]:
                selected = b.day.dt.month.isin(months).to_numpy()[::24]
                seasons.append(
                    dict(
                        site=code,
                        method=name,
                        season=season,
                        days=selected.sum(),
                        freeze_mae_ch=abs(f - fr)[selected].mean(),
                        thaw_mae_ch=abs(t - tr)[selected].mean(),
                        thaw_bias_ch=(t - tr)[selected].mean(),
                    )
                )

            result.append(
                dict(
                    site=code,
                    method=name,
                    days=len(b) // 24,
                    air_mae_c=abs(b[name] - b.tmpc).mean(),
                    freeze_mae_ch=abs(f - fr).mean(),
                    thaw_mae_ch=abs(t - tr).mean(),
                    wet_transition_h=len(wet),
                    wet_transition_mae_c=abs(wet[name] - wet.tmpc).mean(),
                    reports=len(hit),
                    rain=reports.phase.eq(0).sum(),
                    rain_hit=(hit & ~predicted).sum(),
                    snow=reports.phase.eq(1).sum(),
                    snow_hit=(hit & predicted).sum(),
                    correct=hit.sum(),
                    accuracy_pct=100 * hit.mean(),
                    rst0_correct=reports[name].le(0).eq(reports.phase).sum(),
                    rst_s12_correct=reports[name].le(-1.5).eq(reports.phase).sum(),
                )
            )
    pd.DataFrame(result).to_csv(HERE / "airports.csv", index=False, float_format="%.9g")
    pd.DataFrame(seasons).to_csv(HERE / "seasons.csv", index=False, float_format="%.9g")
    stats = []
    for group, z in [("all", x), ("without_BTV", x[x.station != "BTV"])]:
        w = z[z.p01m.gt(0) & z.tmpc.between(-3, 5)]
        r = w.dropna(subset=["phase"])
        for metric, rows, delta in [
            ("air_mae_c", z, abs(z.embedded - z.tmpc) - abs(z.daily - z.tmpc)),
            ("transition_mae_c", w, abs(w.embedded - w.tmpc) - abs(w.daily - w.tmpc)),
            (
                "phase_pp",
                r,
                100
                * (
                    r.embedded_snow.ge(0.5).eq(r.phase).astype(int)
                    - r.daily_snow.ge(0.5).eq(r.phase).astype(int)
                ),
            ),
        ]:
            stats.append(compare(group, metric, rows.day, "daily", "embedded", delta))
    pd.DataFrame(stats).to_csv(HERE / "paired.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    cache, work, cl = map(lambda s: Path(s).resolve(), sys.argv[1:])
    x = pd.concat(
        [paired(cache, work, cl, k, v) for k, v in SITES.items()], ignore_index=True
    )
    scores(x)
