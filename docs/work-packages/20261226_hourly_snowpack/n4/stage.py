"""Freeze weather, controls, observation days and exclusions before N4 runs."""

import hashlib
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BLACK = HERE.parents[1] / "20261223_blackwood_snow"
FIX = Path("tests/fixtures/snotel_observed")
AIR = BLACK / "air"
sys.path[:0] = [str(AIR), str(BLACK / "snow")]
# isort: split
from compare import observations
from run import SITES, stage

NAMES = {
    623: "Mica Creek",
    428: "CSS Lab",
    679: "Paradise",
    766: "Snowbird",
    663: "Niwot",
    **SITES.name.to_dict(),
}
CASES = ["legacy", "phase", "pack", "both"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def obs(site, fixture, index):
    if fixture:
        raw = pd.read_csv(
            FIX / f"observations/sites/{fixture}.csv",
            parse_dates=["date"],
            index_col="date",
        )
        assert (
            raw.index.is_unique
            and (raw.station_triplet.str[:3].astype(int) == site).all()
        )
        x = raw.reindex(index)
        gauge = x.observed_precip_mm
        oct1 = (index.month == 10) & (index.day == 1)
        return pd.DataFrame(
            {
                "swe": x.observed_swe_mm,
                "depth": x.observed_snow_depth_m,
                "density": x.observed_density_kg_m3,
                "precip": gauge.diff().mask(oct1, gauge),
                "low": x.observed_tmin_c,
                "high": x.observed_tmax_c,
                "soil": x.observed_soil_temp_c,
                "sensor": x.observed_soil_temp_depth_m,
                "flag": x.quality_flag.fillna("no_row"),
            }
        )
    x = observations(site).reindex(index)
    return pd.DataFrame(
        {
            "swe": x.obs_swe,
            "depth": x.obs_depth,
            "density": np.nan,
            "precip": x.obs_p,
            "low": x.obs_low,
            "high": x.obs_high,
            "soil": np.nan,
            "sensor": np.nan,
            "flag": x.WTEQ + ";" + x.SNWD + ";" + x.PREC,
        }
    )


def weather(file):
    if file.suffix == ".parquet":
        a = pd.read_parquet(file)
        x = a[
            [
                "year",
                "month",
                "day_of_month",
                "precip_mm",
                "duration_h",
                "tmin_c",
                "tmax_c",
                "tdew_c",
            ]
        ].copy()
        x.columns = ["year", "month", "day", "pr", "duration", "tmin", "tmax", "dew"]
    else:
        x = pd.read_csv(
            file,
            sep=r"\s+",
            skiprows=15,
            names=[
                "day",
                "month",
                "year",
                "pr",
                "duration",
                "tp",
                "ip",
                "tmax",
                "tmin",
                "rad",
                "wind",
                "direction",
                "dew",
            ],
        )
    x.index = pd.to_datetime(x[["year", "month", "day"]])
    assert x.tmin.le(x.tmax).all() and x.pr.ge(0).all()
    return x[["pr", "duration", "tmin", "tmax", "dew"]]


def native(work, site, fixture):
    folder = work / str(site)
    folder.mkdir()
    for p in (FIX / fixture).iterdir():
        if p.is_file():
            shutil.copy(p, folder)
    run = next(folder.glob("*.run"))
    subprocess.run([sys.executable, "-B", "tools/convert_run.py", run], check=True)
    text = (
        run.with_suffix(".run.toml")
        .read_text()
        .replace('water_balance = "daily"', 'water_balance = "hourly"')
    )
    file = next(folder.glob("*.cli"))
    if site == 428:
        original = file.read_text()
        assert original.count("  -0.1  -0.0   21") == 1
        for label, values in [
            ("daily", " -0.05 -0.05   21"),
            ("swap", "  -0.0  -0.1   21"),
        ]:
            path = folder / (label + ".cli")
            path.write_text(original.replace("  -0.1  -0.0   21", values))
            yield label, text.replace(file.name, path.name)
    else:
        yield "daily", text


def configs(work, cl, site, fixture):
    folder = work / str(site)
    if fixture:
        yield from native(work, site, fixture)
        return
    list(stage(work, Path("tests/fixtures/blackwood_air"), cl, site))
    for label in ["daily", "embedded"]:
        digest = sha(folder / (label + ".cli.parquet"))
        assert (
            f"{site} {label} {digest}" in (AIR / "climate.txt").read_text().splitlines()
        )
        yield (
            label,
            (folder / f"S-rst-{label}.toml")
            .read_text()
            .replace("distributed_hydrology = false\n", ""),
        )


def variants(text):
    for mode in "DS":
        for case in CASES:
            s = f"distributed_hydrology = {str(mode == 'D').lower()}\n" + text
            if case in ("phase", "both"):
                s = s.replace(
                    "[inputs.snow]",
                    "[inputs.snow]\nprecipitation_phase='harder_pomeroy_hourly'\nhp_phase_temperature_offset_c=0.0",
                )
            if case in ("pack", "both"):
                s = s.replace(
                    "ssd = 250.0",
                    "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=1.0\nalbedo=0.5",
                )
            data = tomllib.loads(s)
            snow = data["inputs"]["snow"]
            assert data["water_balance"] == "hourly" and snow["newsnw"] == 100
            assert ("ssd" in snow) == (case in ("legacy", "phase"))
            yield mode, case, s


def runs(mask):
    pos = np.flatnonzero(mask)
    return " ".join(
        str(g[0]) if len(g) == 1 else f"{g[0]}-{g[-1]}"
        for g in np.split(pos, np.flatnonzero(np.diff(pos) > 1) + 1)
        if len(g)
    )


def main(work, cl):
    work.mkdir(parents=True)
    for file in ["tests/fixtures/snow.sha256", AIR / "snapshot.sha256"]:
        subprocess.run(["sha256sum", "--quiet", "-c", file], check=True)
    new = {
        int(r.triplet[:3]): r.fixture
        for r in pd.read_csv(HERE.parent / "stations.csv").itertuples()
    }
    jobs = []
    masks = []
    flags = []
    digests = {}
    for site, name in NAMES.items():
        folder = work / str(site)
        fixture = new.get(site)
        first = 1986 if site in [623, 766] else 1980
        last = 2024 if fixture else 2025
        calendar = pd.date_range(f"{first}-01-01", f"{last}-12-31")
        dates = calendar[
            (calendar >= f"{first + 2}-10-01") & (calendar <= f"{last}-09-30")
        ]
        x = obs(site, fixture, calendar)
        x["wy"] = calendar.year + (calendar.month >= 10)
        for wy, g in x.loc[dates].groupby("wy"):
            masks.append(
                {
                    "id": site,
                    "wy": wy,
                    "n": len(g),
                    "swe": g.swe.count(),
                    "depth": g.depth.count(),
                    "both_positive": (g.swe.gt(0) & g.depth.gt(0)).sum(),
                    "reported_density": g.density.count(),
                    "soil": g.soil.count(),
                    "annual": g.swe.notna().all() and g.swe.max() > 0,
                    **{
                        k + "_days": runs(g[k].notna())
                        for k in ["swe", "depth", "soil", "precip"]
                    },
                }
            )
        for flag, num in x.loc[dates].flag.value_counts().items():
            flags.append({"id": site, "flag": flag, "days": num})
        for label, text in configs(work, cl, site, fixture):
            data = tomllib.loads(text)
            f = data["inputs"]
            assert (
                f["snow"]["rst"] == (0 if fixture else -1.5)
                and data["years"] == last - first + 1
            )
            weather_data = weather(folder / f["climate"])
            assert calendar.equals(weather_data.index)
            if label == "daily":
                reference = weather_data.pr
            else:
                pd.testing.assert_series_equal(reference, weather_data.pr)
            x.join(weather_data).to_parquet(folder / (label + ".parquet"))
            for k in ["climate", "management", "soil", "slope", "gwcoeff", "pmetpara"]:
                path = folder / f[k]
                digests[str(path.relative_to(work))] = sha(path)
            for mode, case, s in variants(text):
                key = f"{label}-{mode}-{case}"
                path = folder / (key + ".toml")
                path.write_text(s)
                jobs.append(
                    {
                        "id": site,
                        "name": name,
                        "group": "expansion" if fixture else "Tahoe",
                        "weather": label,
                        "mode": mode,
                        "case": case,
                        "key": key,
                        "start": first,
                        "end": last,
                        "days": len(calendar),
                        "from": dates[0].date(),
                        "to": dates[-1].date(),
                        "rst": f["snow"]["rst"],
                        "sha256": sha(path),
                    }
                )
    for name, table in [("runs", jobs), ("masks", masks), ("flags", flags)]:
        pd.DataFrame(table).to_csv(work / (name + ".csv"), index=False)
    (work / "inputs.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(digests.items()))
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
