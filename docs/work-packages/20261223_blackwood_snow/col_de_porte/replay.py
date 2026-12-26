"""Manual snow column experiment at Col de Porte. No watershed or production runs."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "outflow"))
# isort: split
from sources import SOURCES, check, table
from study import profile, state

ARMS = ["gate", "bulk", "drain", "contact"]
CASES = ["hourly", "reflection", "daily"]
C = 2.1 / 333.4


def save(name, rows):
    pd.DataFrame(rows).to_csv(HERE / f"{name}.csv", index=False, float_format="%.10g")


def forcing(source):
    for key, (_, digest) in SOURCES.items():
        if key.endswith(".tab"):
            check(source / key, digest)
    met = table(source / "774240.tab")
    daily = table(source / "774237.tab")
    disk = table(source / "774221.tab")
    snow = table(source / "774238.tab")
    complete = met.resample("D").size()
    x = met.loc[met.index.normalize().isin(complete[complete == 24].index)].copy()
    x.columns = [
        "air",
        "specific",
        "wind",
        "rain",
        "snow",
        "lw",
        "direct",
        "diffuse",
        "pressure",
    ]
    x["season"] = x.index.year + (x.index.month >= 8)
    x["first"] = x.season.ne(x.season.shift())
    x["j"] = x.index.day_of_year
    x["sw"] = x.direct + x.diffuse
    x["rad"] = x.sw * 0.0036  # W/m² to MJ/m² over the hour
    # q = mass of water vapour / total mass of moist air
    q = x.specific / 1000
    pressure = x.pressure * 100 * q / (0.622 + 0.378 * q)
    log_ratio = np.log(pressure / 611.0)
    x["dew"] = 237.3 * log_ratio / (17.3 - log_ratio)
    x[["rain", "snow"]] *= 3600
    x["p"] = x.rain + x.snow
    dates = x.index.normalize()
    g = x.groupby(dates)
    x["day_sw"] = g.rad.transform("sum")
    x["mid"] = (g.air.transform("min") + g.air.transform("max")) / 2
    s = snow.reindex(x.index)
    x["depth"] = s.iloc[:, 0]
    x["skin"] = s.iloc[:, 1]
    x["albedo"] = s.iloc[:, 7]
    x["q1"] = (s.iloc[:, 2] / 24).round(1)
    x["q5"] = (s.iloc[:, 3] / 25).round(1)
    v = disk.reindex(x.index)
    x["profile"] = state(
        profile(x, v.iloc[:, 1:12].to_numpy(), v.iloc[:, 12:23].to_numpy())
    )
    x["manual"] = daily.iloc[:, 5].set_axis(daily.index + pd.Timedelta(hours=12))
    x["counter"] = daily.iloc[:, 4].set_axis(daily.index + pd.Timedelta(hours=12))
    x["dry"] = x.groupby("season").p.transform(lambda z: z.rolling(24).sum() == 0)
    rows = []
    for yr, b in x.groupby("season"):
        assert (b.index.to_series().diff().iloc[1:] == pd.Timedelta(hours=1)).all()
        start = b.index[0]
        measured = daily.iloc[:, 0].loc[start:]
        first = measured.first_valid_index()
        assert measured[first] == 0 and b.snow.loc[:first].sum() == 0
        tail = met.loc[b.index[-1] + pd.Timedelta(hours=1) : pd.Timestamp(yr, 7, 31)]
        rows.append(
            {
                "season": yr,
                "start": start,
                "last": b.index[-1],
                "hours": len(b),
                "first_bare_day": first,
                "tail_hours": len(tail),
                "tail_p_mm": tail.iloc[:, [3, 4]].sum().sum() * 3600,
                "tail_snow_mm": tail.iloc[:, 4].sum() * 3600,
                "observed_end_depth_m": b.depth.iloc[-1],
                "rain_mm": b.rain.sum(),
                "snow_mm": b.snow.sum(),
                "hours_depth": b.depth.count(),
                "manual": b.manual.count(),
                "counter": b.counter.count(),
                "q1": b.q1.count(),
                "q5": b.q5.count(),
            }
        )
    save("coverage", rows)
    return x


def adapt(x, case):
    w = x.copy()
    w["alpha"] = 0.50
    if case == "reflection":
        # Use the measured ratio only where snow is observed. Values are
        # fractions despite the PANGAEA percent heading.
        take = w.depth.gt(0) & w.albedo.notna()
        w.loc[take, "alpha"] = w.loc[take, "albedo"]
    elif case == "daily":
        w[["dew", "wind"]] = w.groupby(w.index.normalize())[["dew", "wind"]].transform(
            "mean"
        )
    return w


def run(w, exe):
    names = [
        "first",
        "j",
        "day_sw",
        "mid",
        "air",
        "dew",
        "wind",
        "rad",
        "alpha",
        "rain",
        "snow",
    ]
    inputs = w[names].astype(float)
    inputs[["rain", "snow"]] /= 1000
    assert np.isfinite(inputs).all().all()
    a = subprocess.run(
        [exe],
        input=inputs.to_numpy(dtype="<f8").tobytes(),
        capture_output=True,
        check=True,
    )
    fields = [
        "swe",
        "depth",
        "temp",
        "out",
        "melt",
        "freeze",
        "passage",
        "heat",
        "excess",
        "unused",
        "cold_h",
    ]
    columns = ["cloud", "q0", "k", "rain_heat", "gate_swe", "gate_out", "gate_melt"] + [
        arm + "_" + f for arm in ARMS[1:] for f in fields
    ]
    y = pd.DataFrame(
        np.frombuffer(a.stdout, dtype="<f8").reshape(len(w), len(columns)),
        index=w.index,
        columns=columns,
    ).copy()
    for c in columns:
        if c != "cloud" and not c.endswith(("_temp", "_depth", "_cold_h")):
            y[c] *= 1000  # convert m to mm
    y["gate_freeze"] = 0.0
    return w.join(y)


def opening(x, v):
    return v.shift().mask(x["first"], 0.0)


def audit(x, case, mode):
    # Independent hourly stock and energy checks in mm and melt-equivalent mm.
    rows = []
    for arm in ARMS:
        b = x.filter(regex=f"^{arm}_").rename(columns=lambda c, a=arm: c[len(a) + 1 :])
        ice = opening(x, b.swe)
        size = ice + x.p
        eps = np.finfo("f8" if mode == "D" else "f4").eps
        water = size - b.out - b.swe
        solid = ice + x.snow + b.freeze - b["melt"] - b.swe
        liquid = x.rain + b["melt"] - b.freeze - b.out
        for v in (water, solid, liquid):
            assert (v.abs() <= 64 * eps * size).all(), (
                case,
                mode,
                arm,
                v.abs().nlargest(3),
            )
        assert (b[["swe", "out", "melt", "freeze"]] >= 0).all().all()
        if arm != "gate":
            assert ((b.depth > 0) == (b.swe > 0)).all() and (
                b.swe <= 917 * b.depth * (1 + 16 * eps)
            ).all()
            assert (
                b.temp.between(-273.15, 0).all()
                and (b.loc[b.swe == 0, "temp"] == 0).all()
            )
            if arm == "contact":
                assert (b.loc[b.out > 0, "temp"] == 0).all()
            air = x.air.astype("f4").astype(float).clip(upper=0)
            heat = (
                C * (ice * opening(x, b.temp) + x.snow * air - b.swe * b.temp)
                + x.rain
                + x.rain_heat
                + b.heat
                - b.excess
                - b.out
            )
            assert (
                heat.abs()
                <= 128 * eps * (size + x.q0.abs() + b.heat.abs() + x.rain_heat.abs())
            ).all(), (case, mode, arm, heat.abs().nlargest())
        else:
            heat = pd.Series(np.nan, index=x.index)
        for yr, u in x.groupby("season"):
            idx = u.index
            take = b.loc[idx]
            last = take.swe.iloc[-1]
            rows.append(
                {
                    "case": case,
                    "mode": mode,
                    "arm": arm,
                    "season": yr,
                    "hours": len(u),
                    "p": u.p.sum(),
                    "out": take.out.sum(),
                    "terminal": last,
                    "residual": u.p.sum() - take.out.sum() - last,
                    "max_water": water.loc[idx].abs().max(),
                    "max_ice": solid.loc[idx].abs().max(),
                    "max_liquid": liquid.loc[idx].abs().max(),
                    "max_heat": heat.loc[idx].abs().max(),
                    "heat_residual": heat.loc[idx].sum(min_count=1),
                    "melt": take["melt"].sum(),
                    "freeze": take.freeze.sum(),
                    "passage": take.passage.sum() if arm != "gate" else 0,
                    "atmosphere": take.heat.sum() if arm != "gate" else np.nan,
                    "excess": take.excess.sum() if arm != "gate" else np.nan,
                    "unused": take.unused.sum() if arm != "gate" else np.nan,
                }
            )
    return rows


def main(source, work):
    work.mkdir(exist_ok=True)
    x = forcing(source)
    balances = []
    pairs = []
    for mode, opts in [("D", []), ("S", ["--cfg", "standard"])]:
        subprocess.run(
            [
                "rustc",
                "--edition",
                "2024",
                "-O",
                *opts,
                HERE / "column.rs",
                "-o",
                work / mode,
            ],
            check=True,
        )
    for case in CASES:
        w = adapt(x, case)
        a, b = [run(w, work / mode) for mode in "DS"]
        for k, v in [("D", a), ("S", b)]:
            balances.extend(audit(v, case, k))
        for arm in ARMS:
            for field in ["swe", "out", "melt", "freeze"]:
                tag = f"{arm}_{field}"
                delta = (a[tag] - b[tag]).abs()
                at = delta.idxmax()
                pairs.append(
                    {
                        "case": case,
                        "arm": arm,
                        "field": field,
                        "time": at,
                        "maximum": delta.max(),
                        "distributed": a[tag][at],
                        "standard": b[tag][at],
                        "total_d": a[tag].sum(),
                        "total_s": b[tag].sum(),
                    }
                )
        a.to_parquet(work / (case + ".parquet"))
        print(case, len(a), "hours verified")
    save("balance", balances)
    save("paired", pairs)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
