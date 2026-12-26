"""Build only the scratch runner, preserving the Col de Porte column and its weather."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "radiation"))
sys.path.insert(0, str(ROOT.parent / "col_de_porte"))
# isort: split
from compare import complete
from heat import FREEZE, REPLAY, SIGMA, B, C, F, exchange, opening, reference

TRIALS = ["control", "longwave", "solar", "both"]
REFS = ["lw250", "both250", "lw0625", "both0625"]
FIELDS = [
    "q0",
    "k",
    "rain_heat",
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
SLOPE = 4 * SIGMA * FREEZE**3


def save(name, rows):
    pd.DataFrame(rows).to_csv(ROOT / (name + ".csv"), index=False, float_format="%.11g")


def build(work, mode):
    # Use the exact original Rust definitions, replacing only its binary
    # entry point in memory. Includes resolve relative to the original file.
    defs, entry, _ = (
        (REPLAY / "column.rs").read_text().partition("fn main() -> io::Result<()> {")
    )
    assert entry
    program = (
        defs.replace('include!("../', f'include!(r"{REPLAY.parent}/')
        + (ROOT / "run.rs").read_text()
    )
    exe = work / mode
    flags = ["--cfg", "standard"] if mode == "S" else []
    subprocess.run(
        ["rustc", "--edition", "2024", "-O", *flags, "-", "-o", exe],
        cwd=REPLAY,
        input=program.encode(),
        check=True,
    )
    return exe


def inputs(folder):
    prior = pd.read_parquet(folder / "hourly.parquet")
    x = reference(prior)
    fields = [
        "air",
        "dew",
        "wind",
        "rad",
        "sw",
        "lw",
        "albedo",
        "depth",
        "skin",
        "skin_ok",
        "profile",
        "season",
        "dry",
        "first",
        "p",
        "rain",
        "snow",
        "q1",
        "q5",
        "manual",
        "counter",
        "cloud",
    ]
    w = x[fields].copy()
    w["substitute"] = x.depth.gt(0) & x.albedo.notna()
    w["original_sw"] = x.solar
    w["original_lw"] = x.lw_emp
    w["ds"] = (x.absorbed - x.solar).where(w.substitute, 0.0)
    w["dl"] = x.lw_ref - x.lw_emp
    args = w[
        ["first", "air", "dew", "wind", "rad", "cloud", "rain", "snow", "ds", "dl"]
    ].astype(float)
    args[["rain", "snow"]] /= 1000
    assert np.isfinite(args).all().all()
    return w, prior, args.to_numpy(dtype="<f8").tobytes()


def run(work, mode, w, args):
    exe = build(work, mode)
    result = subprocess.run([exe], input=args, stdout=subprocess.PIPE, check=True)
    keys = TRIALS + (REFS if mode == "D" else [])
    a = np.frombuffer(result.stdout, dtype="<f8").reshape(
        len(w), len(keys), len(FIELDS)
    )
    out = {}
    for j, key in enumerate(keys):
        v = pd.DataFrame(a[:, j, :].copy(), index=w.index, columns=FIELDS)
        for k in FIELDS:
            if k not in ("depth", "temp", "cold_h"):
                v[k] *= 1000
        out[key] = v
    return out


def audit(w, y, mode, key):
    eps = np.finfo("f8" if mode == "D" else "f4").eps
    ice = opening(w, y.swe)
    water = ice + w.p - y.swe - y.out
    solid = ice + w.snow + y.freeze - y["melt"] - y.swe
    liquid = w.rain + y["melt"] - y.freeze - y.out
    cold = C * (y.swe * y.temp - ice * opening(w, y.temp))
    fresh = C * w.snow * w.air.astype("f4").astype(float).clip(upper=0)
    energy = fresh + w.rain + y.rain_heat + y.heat - y.excess - y.out - cold
    mag = ice + w.p
    for v in [water, solid, liquid]:
        assert (v.abs() <= 64 * eps * mag).all(), (mode, key, v.abs().nlargest())
    assert (
        energy.abs()
        <= 128 * eps * (mag + y.q0.abs() + y.heat.abs() + y.rain_heat.abs())
    ).all(), (mode, key, energy.abs().nlargest())
    assert y[["swe", "depth", "out", "melt", "freeze"]].ge(0).all().all()
    assert y.temp.between(-273.15, 0).all() and y.loc[y.swe.eq(0), "temp"].eq(0).all()
    assert (y.depth.gt(0) == y.swe.gt(0)).all() and (
        y.swe <= 917 * y.depth * (1 + 16 * eps)
    ).all()
    for season, section in w.groupby("season"):
        i = section.index
        a = y.loc[i]
        yield {
            "mode": mode,
            "case": key,
            "season": season,
            "hours": len(i),
            "rain": section.rain.sum(),
            "snow": section.snow.sum(),
            "out": a.out.sum(),
            "melt": a["melt"].sum(),
            "freeze": a.freeze.sum(),
            "terminal": a.swe.iloc[-1],
            "temperature": a.temp.iloc[-1],
            "water_residual": section.p.sum() - a.out.sum() - a.swe.iloc[-1],
            "max_water": water.loc[i].abs().max(),
            "max_ice": solid.loc[i].abs().max(),
            "max_liquid": liquid.loc[i].abs().max(),
            "fresh": fresh.loc[i].sum(),
            "atmospheric": a.heat.sum(),
            "rain_heat": a.rain_heat.sum(),
            "excess": a.excess.sum(),
            "unused": a.unused.sum(),
            "delta_cold": cold.loc[i].sum(),
            "max_heat": energy.loc[i].abs().max(),
            "heat_residual": energy.loc[i].sum(),
        }


def terms(w, y, key):
    # Verify heat over the actual exchange duration, integrated from the
    # analytic temperature response, including the end of the last ice.
    a = w.copy()
    for k in FIELDS:
        a[k if k in ("q0", "k", "rain_heat") else "bulk_" + k] = y[k]
    h, t, fourth = exchange(a)
    lw = key in ["longwave", "both"]
    solar = key in ["solar", "both"]
    s = w.original_sw + (w.ds if solar else 0)
    l = w.original_lw + (w.dl if lw else 0)
    slope = SLOPE if lw else B
    v = pd.DataFrame(index=w.index)
    v["hours"] = h
    v["solar"] = s * h / F
    v["longwave"] = (l * h - slope * t) / F
    v["wind"] = ((F * y.q0 - s - l) * h - (F * y.k - slope) * t) / F
    v["nonlinear"] = (w.lw * h - SIGMA * fourth) / F
    v["tangent_error"] = v.longwave - v.nonlinear if lw else np.nan
    np.testing.assert_allclose(
        v.solar + v.longwave + v.wind, y.heat, rtol=0, atol=1e-11
    )
    return v


def compare(a, b, case, comparison):
    for k in ["swe", "out", "melt", "freeze", "temp", "depth"]:
        valid = (a.swe.gt(0) & b.swe.gt(0)) if k == "temp" else a[k].notna()
        delta = a.loc[valid, k] - b.loc[valid, k]
        at = delta.abs().idxmax()
        yield {
            "case": case,
            "comparison": comparison,
            "field": k,
            "n": len(delta),
            "different_ice": a.swe.gt(0).ne(b.swe.gt(0)).sum(),
            "mae": delta.abs().mean(),
            "maximum": abs(delta[at]),
            "date": at,
            "first": a[k][at],
            "second": b[k][at],
            "total_first": a.loc[valid, k].sum(),
            "total_second": b.loc[valid, k].sum(),
        }


def main(folder, work):
    work.mkdir(exist_ok=True)
    w, prior, args = inputs(folder)
    first = run(work, "D", w, args)
    control = first["control"]
    for k in FIELDS:
        np.testing.assert_array_equal(
            control[k], prior[k if k in ("q0", "k", "rain_heat") else "bulk_" + k]
        )
    print("Control matched hourly archive exactly", len(w), flush=True)
    second = run(work, "S", w, args)
    balances = []
    pairs = []
    for mode, runs in [("D", first), ("S", second)]:
        for key, y in runs.items():
            balances.extend(audit(w, y, mode, key))
            if mode == "D":
                if key in TRIALS:
                    pairs.extend(compare(y, second[key], key, "D_vs_S"))
                    y = y.join(terms(w, y, key).add_prefix("flux_"))
                y.to_parquet(work / (key + ".parquet"))
                print(
                    key,
                    "pit",
                    y.swe[w.manual.notna()].mean(),
                    "mae",
                    (w.manual - y.swe).abs().mean(),
                    "min temp",
                    y.temp.min(),
                    "q5 mae",
                    (w.q5 - y.out)[complete(w)].abs().mean(),
                    flush=True,
                )
    for key, coarse, fine in [
        ("longwave", "lw250", "lw0625"),
        ("both", "both250", "both0625"),
    ]:
        pairs.extend(compare(first[key], first[fine], key, "linear_vs_fine"))
        pairs.extend(compare(first[coarse], first[fine], key, "coarse_vs_fine"))
    w.to_parquet(work / "weather.parquet")
    save("balance", balances)
    save("numerics", pairs)


if __name__ == "__main__":
    main(*[Path(name).resolve() for name in sys.argv[1:]])
