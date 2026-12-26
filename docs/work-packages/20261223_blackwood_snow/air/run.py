"""Blackwood point controls. No calibration. Use a fresh work directory."""

from pathlib import Path
import gzip, hashlib, io, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
SITES = pd.read_csv(
    HERE.parents[1] / "20261222_s8_blackwood/calibration/storm/sites.csv"
)
SITES.index = SITES.stationTriplet.str[:3].astype(int)
DATES = pd.date_range("1980-01-01", "2025-12-31")
RUNS = Path("tests/fixtures/blackwood_snow/runs")
FOREST = Path("target/release/wepp-forest-rs").resolve()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stage(work, cache, cl, site, swap=False):
    name = str(site) + ("-swap" if swap else "")
    folder = work / name
    folder.mkdir()
    s = SITES.loc[site]
    donor = gzip.decompress((cache / "station.par.gz").read_bytes())
    with np.load(cache / f"{site}.npz") as src:
        source = src["pixel_csv"].tobytes()
        x = src["air_c"]
        lat, lon = float(src["lat"]), float(src["lon"])
    assert f"{name} {lat} {lon} {sha(x.tobytes())}" in (HERE / "climate.txt").read_text().splitlines()

    sums = {
        k: v
        for v, k in (
            r.split() for r in (HERE / "gridmet.sha256").read_text().splitlines()
        )
    }
    assert sha(source) == sums[f"{site}/pixel.csv"]
    assert sha(donor) == sums["2015_par_files/ca048758.par"]
    (folder / "station.par").write_bytes(donor)
    raw = pd.read_csv(io.BytesIO(source), index_col=0, parse_dates=True)
    assert raw.index.equals(DATES) and raw.notna().all().all()
    lo, hi = raw.tmmn - 273.15, raw.tmmx - 273.15
    bad = lo > hi
    assert bad.sum() == (5 if site == 724 else 0)
    fixed = (lo + hi) / 2
    table = pa.table(
        dict(
            date=DATES.date,
            valid=~bad,
            pr=raw.pr * 1.2,
            low=lo.mask(bad, hi if swap else fixed),
            high=hi.mask(bad, lo if swap else fixed),
            rmin=raw.rmin,
            rmax=raw.rmax,
            solar=raw.srad * 2.0645,
            speed=raw.vs,
            direction=raw.th,
        )
    )
    pq.write_table(table, folder / "input.parquet")
    utc = pd.date_range(
        "1980-01-01 08:00", periods=len(DATES) * 24, freq="h", tz="UTC"
    ).as_unit("us")
    pq.write_table(pa.table({"utc": utc, "air": x}), folder / "hourly.parquet")
    print(name, lat, lon, sha(x.tobytes()), flush=True)
    extra = """  hourly:
    parquet: hourly.parquet
    source: era5_land
    timestamp_utc: utc
    utc_offset_minutes: -480
    air_temperature: {column: air, unit: degC}
    method: bounded_smooth_v1
"""
    for label, profile, hours in [
        ("daily", "observed_parquet_v1", ""),
        ("embedded", "observed_hourly_parquet_v1", extra),
    ]:
        spec = f"""cligen_runspec: 1
station: {{par: station.par}}
mode: observed
generation_profile: {profile}
simulation: {{begin_year: 1980, years: 46, interpolation: fourier}}
rng: {{burn: 0}}
observed:
  location: {{latitude_deg: {s.latitude}, longitude_deg: {s.longitude}, elevation_m: {s.elevation * 0.3048}}}
  parquet: input.parquet
  source: gridMET
  calendar: masked_gregorian_v1
  humidity: melodist_h4_v1
  columns:
    date: date
    source_observed: valid
    precip_mm: pr
    tmin_c: low
    tmax_c: high
    rhmin_pct: rmin
    rhmax_pct: rmax
    solar_langley_day: solar
    wind_velocity_m_s: speed
    wind_direction_deg: direction
{hours}output: {{cli: {label}.cli, parquet: {label}.cli.parquet}}
"""
        (folder / f"{label}.yaml").write_text(spec)
        subprocess.run(
            [cl / "target/debug/cligen", "run", f"{label}.yaml"],
            cwd=folder,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        path = folder / f"{label}.cli.parquet"
        print(name, label, sha(path.read_bytes()), flush=True)
        t = pq.read_table(path)
        np.testing.assert_array_equal(t["precip_mm"].to_numpy(), raw.pr * 1.20)
        if label == "daily":
            control = t
        else:
            for field in control.column_names:
                if field not in ("generation_profile", "run_id"):
                    assert control[field].equals(t[field]), field
    for f in ["p195.man", "p195.sol", "gwcoeff.txt", "pmetpara.txt"]:
        shutil.copyfile(RUNS / f, folder / f)
    (folder / "p195.slp").write_text("97.5\n1\n180 1\n2 1\n0, 0 1, 0\n")
    for dist in ["D", "S"]:
        for rule in ["rst", "hp"]:
            for air in ["daily", "embedded"]:
                key = f"{dist}-{rule}-{air}"
                text = (
                    (RUNS / "p195.run.toml")
                    .read_text()
                    .replace("p195.cli", f"{air}.cli.parquet")
                )
                if dist == "S":
                    text = text.replace(
                        "distributed_hydrology = true", "distributed_hydrology = false"
                    )
                if rule == "hp":
                    text += '\nprecipitation_phase = "harder_pomeroy_hourly"\nhp_phase_temperature_offset_c = 0.0\n'
                (folder / f"{key}.toml").write_text(text)
                yield folder, key


def run(job):
    folder, key = job
    with (folder / f"{key}.log").open("w") as log:
        subprocess.run(
            [FOREST, "hillslopes", key, key + ".toml", "--threads", "1"],
            cwd=folder,
            check=True,
            stdout=log,
            stderr=subprocess.STDOUT,
        )


if __name__ == "__main__":
    work, cache, cl = map(lambda s: Path(s).resolve(), sys.argv[1:4])
    work.mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        jobs = []
        for name in sys.argv[4:] or ["848", "809", "724", "784", "724-swap"]:
            jobs.extend(
                pool.submit(run, job)
                for job in stage(work, cache, cl, int(name[:3]), "-" in name)
            )
        for job in jobs:
            job.result()
