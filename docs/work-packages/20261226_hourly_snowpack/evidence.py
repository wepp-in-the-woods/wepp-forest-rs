"""Observed albedo and independent one-hour examples for the proposed contract."""

import json
import math
import sys
from pathlib import Path

import pandas as pd

SNOW = Path(__file__).resolve().parents[1] / "20261223_blackwood_snow"
sys.path.insert(0, str(SNOW / "outflow"))
# isort: split
from sources import SOURCES, check, table


def observations(folder):
    for name in ("774240.tab", "774238.tab"):
        check(folder / name, SOURCES[name][1])
    met = table(folder / "774240.tab")
    snow = table(folder / "774238.tab")
    # Keep the complete-day histories and the station hour labels of the
    # coupled comparison. The archive stores albedo as a fraction.
    history = pd.read_csv(SNOW / "col_de_porte/coverage.csv")
    hours = pd.DatetimeIndex(
        [
            t
            for r in history.itertuples()
            for t in pd.date_range(r.start, r.last, freq="h")
        ]
    )
    assert len(hours) == 103968 and hours.is_unique
    incoming = met["DIR [W/m**2]"] + met["DIF [W/m**2]"]
    x = pd.DataFrame(
        {
            "solar": incoming,
            "depth": snow.iloc[:, 0],
            "alpha": snow["Albedo [%] (Calculated)"],
        },
        index=hours,
    )
    available = x.depth.gt(0) & x.solar.gt(0)
    valid = x.loc[available & x.alpha.notna()].copy()
    assert len(valid) == 21561 and valid.alpha.between(0, 1).all()
    valid["reflected"] = valid.alpha * valid.solar
    # The ratio of sums preserves absorbed energy on the same timestamps.
    seasons = valid.index.year + (valid.index.month >= 8)
    records = []
    for season, g in [*valid.groupby(seasons), ("all", valid)]:
        days = g.groupby(g.index.normalize())
        daily = (days.reflected.sum() / days.solar.sum())[days.size() > 5]
        effective = g.reflected.sum() / g.solar.sum()
        assert math.isclose(
            (1 - effective) * g.solar.sum(), ((1 - g.alpha) * g.solar).sum()
        )
        records.append(
            {
                "winter_end": season,
                "hours": len(g),
                "incoming_mj_m2": g.solar.sum() * 0.0036,
                "reflected_mj_m2": g.reflected.sum() * 0.0036,
                "effective": effective,
                "days": len(daily),
                "daily_p05": daily.quantile(0.05),
                "daily_median": daily.median(),
                "daily_p95": daily.quantile(0.95),
            }
        )
    print(
        "Incident sunlight covered",
        valid.solar.sum() / x.loc[available, "solar"].sum(),
        file=sys.stderr,
    )
    return pd.DataFrame(records)


def station_inventory():
    """Report available observations before any warmup, pairing or QC exclusions."""
    fixtures = SNOW.parents[2] / "tests/fixtures/snotel_observed/observations"
    sites = json.loads((fixtures / "manifest.json").read_text())["sites"]
    rows = []
    for site in sites:
        obs = pd.read_csv(fixtures / site["observation_file"])
        assert obs.date.is_unique and len(obs) == site["row_count"]
        assert obs.station_triplet.eq(site["station_triplet"]).all()
        swe, depth = obs.observed_swe_mm, obs.observed_snow_depth_m
        both = (swe > 0) & (depth > 0)
        density = obs.observed_density_kg_m3.count()
        assert density == site["paired_swe_depth_count"]
        rows.append(
            {
                "fixture": site["fixture"],
                "triplet": site["station_triplet"],
                "first_row": obs.date.min(),
                "last_row": obs.date.max(),
                "rows": len(obs),
                "swe": swe.count(),
                "depth": depth.count(),
                "both_positive": both.sum(),
                "density": density,
                "water_years_with_positive_pair": obs.water_year[both].nunique(),
            }
        )
    return pd.DataFrame(rows)


def examples():
    # Independent physical examples. No fitted coefficients or model calls.
    def show(*args):
        print(*args, file=sys.stderr)

    # Invert the hourly rain fraction in src/continuous/phase.rs.
    t50 = -math.log(2.50286) / math.log(0.125006)
    show("Particle temperature at equal partition (C)", t50)
    for offset in (-1, 0, 1):
        snow = 10 * (1 - 1 / (1 + 2.50286 * 0.125006 ** (t50 + offset)))
        show("Offset (C), snowfall and rain (mm)", offset, snow, 10 - snow)
    for albedo in (0.5, 0.65, 0.84):
        show("Albedo, absorbed sunlight (W/m2)", albedo, (1 - albedo) * 300)
    for rho in (60, 100, 110):
        show("Fresh density (kg/m3), depth of 10 mm SWE (m)", rho, 10 / rho)
    # Vionnet et al. (2012) with fixed load, no liquid and one layer.
    # Solve in exp(b*rho) independently of the Rust log1p implementation.
    mass, depth, ice_c = 200.0, 1.0, -2.0
    stress = mass * 9.80665 / 2
    b = 0.023
    for factor in (0.5, 1.0, 2.0):
        rate = factor * 250 * stress * math.exp(0.1 * ice_c) / 7.62237e6
        rho = math.log(math.exp(b * mass / depth) + b * rate * 3600) / b
        show("Rate multiplier, depth after one hour (m)", factor, mass / rho)

    temps = pd.read_csv(SNOW / "coupled/temperature.csv")
    probes = temps.query(
        "case=='both' and sample=='joint' and reference=='probes'"
    ).iloc[0]
    show(
        "Compaction rate ratio at mean probe and layer temperatures",
        math.exp(0.1 * (probes.observed - probes.simulated)),
    )


if __name__ == "__main__":
    source, output = map(Path, sys.argv[1:])
    output.mkdir(exist_ok=True, parents=True)
    observations(source).to_csv(
        output / "albedo.csv", index=False, float_format="%.10g"
    )
    station_inventory().to_csv(output / "stations.csv", index=False)
    examples()
