"""Check full records independently before using a watershed history in the fit."""

import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

package = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(package / "outlet"), str(package / "calibration"), str(package)]
from routes import DATES, save
from run import HERE, capacity, geometry, sha
from water import gauge, locations

sys.path.insert(0, str(HERE.parent / "outlet"))
from reduce import audit, check_sources

sys.path.insert(0, str(HERE.parents[1] / "20261228_groundwater/gw7a"))
from verify import read


def check(folder, g, expected, supply, t, f):
    reach = read(folder.parent, "ledger")

    def field(key):
        return reach[key + "_m3"].reshape(-1, 315)

    np.testing.assert_array_equal(
        reach["date"], DATES.to_numpy().astype("datetime64[D]").repeat(315)
    )
    np.testing.assert_array_equal(
        reach["reach_id"], np.tile(np.arange(1, 316), len(DATES))
    )
    start = field("opening_shallow")
    end = field("closing_shallow")
    spill = field("closing_spill")
    cap = field("capacity")
    np.testing.assert_allclose(cap, np.broadcast_to(expected, cap.shape), rtol=1e-12)
    np.testing.assert_array_equal(field("hill_recharge"), supply)
    col = pq.read_table(folder / "chnwb.parquet", columns=["Area (m^2)", "Dp (mm)"])
    np.testing.assert_allclose(
        col[0].to_numpy() * col[1].to_numpy() / 1000,
        field("channel_recharge").ravel(),
        rtol=26 * 2**-23,
    )
    assert not start[0].any() and not field("spill_admitted")[0].any()
    assert np.all((end >= 0) & (end <= cap)) and spill.min() >= 0
    np.testing.assert_array_equal(start[1:], end[:-1])
    np.testing.assert_array_equal(field("spill_admitted")[1:], spill[:-1])
    loss = start * (-np.expm1(-1 / t))
    np.testing.assert_allclose(field("spring"), loss * f, rtol=1e-12)
    np.testing.assert_allclose(field("deep_seepage"), loss * (1 - f), rtol=1e-12)
    np.testing.assert_allclose(
        end + spill,
        start - loss + supply + field("channel_recharge"),
        atol=1e-10,
        rtol=1e-12,
    )
    np.testing.assert_allclose(
        field("deep_seepage").sum(axis=1), g.deep_seepage_m3, rtol=1e-12
    )
    gross = supply.sum() + field("channel_recharge").sum()
    return {
        "spill_pct": 100 * field("spill_admitted").sum() / gross,
        "spring_pct": 100 * field("spring").sum() / gross,
        "deep_pct": 100 * g.deep_seepage_m3.sum() / gross,
        "ending_shallow_and_pending_m3": end[-1].sum() + spill[-1].sum(),
        "gross_m3": gross,
        "channel_recharge_m3": field("channel_recharge").sum(),
        "max_reach_error_m3": abs(field("shallow_residual")).max(),
        "max_basin_error_m3": g.basin_residual_m3.abs().max(),
        "total_basin_error_m3": g.basin_residual_m3.sum(),
        "max_deep_error_m3": g.deep_aquifer_residual_m3.abs().max(),
    }


def intervals(case, g, ref=None):
    x = read(case / "out", "interval")
    np.testing.assert_array_equal(
        x["date"], DATES.to_numpy().astype("datetime64[D]").repeat(144)
    )
    np.testing.assert_array_equal(
        x["start_s"], np.tile(np.arange(0, 86400, 600), len(g))
    )
    q = x["gauge_m3"]
    if ref is not None:
        np.testing.assert_array_equal(q, ref)
    np.testing.assert_array_equal(q, x["routed_m3"])
    np.testing.assert_allclose(x["class_kg"].sum(axis=1), x["sediment_kg"], rtol=1e-13)
    for k in ["gauge_m3", "sediment_kg"]:
        np.testing.assert_allclose(g[k], x[k].reshape(-1, 144).sum(axis=1), rtol=1e-13)
    assert not x["mass_without_water"].any()
    c = x["concentration_mg_l"]
    assert np.array_equal(np.isnan(c), q == 0)
    np.testing.assert_allclose(
        c[q > 0], 1000 * x["sediment_kg"][q > 0] / q[q > 0], rtol=1e-14
    )
    return q


def main(z, w, v, dest, which):
    dest.mkdir(exist_ok=True)
    base = w / "spring100"
    x = geometry(z)
    sources = check_sources(z)
    hill = pd.read_csv(base / "out/sediment_budget.csv", engine="pyarrow").hills_kg
    cases = locations(w, v)
    fixed = None
    if which == "sediment":
        from sediment import GRID

        winner = (dest / "selected.txt").read_text().strip()
        base = cases[winner][0]
        fixed = intervals(base, gauge(base))
        cases = {
            name: (v / name, cases[winner][1], stage)
            for name, (stage, _) in GRID.items()
        }

    def one(name):
        case, (d, t, f), _stage = cases[name]
        folder = case / "out/interchange"
        g = gauge(case)
        k, c = 1e-6, 19
        if which == "sediment":
            k, c, factor, onset, power = GRID[name][1]
            k = float("%.12g" % (k * 1e-6))
            config = tomllib.loads((case / "runs/width.toml").read_text())["inputs"]
            assert config["channel_sediment"] == {
                "settling_factor": factor,
                "remobilization_share": 1.0,
            }
            assert config["r3_response"] == {
                "onset_ratio": onset / c,
                "settling_exponent": power,
            }
            for p in (
                "runs/gw.channel.toml",
                "out/interchange/reach_groundwater.parquet",
                "out/interchange/chanwb.parquet",
            ):
                assert sha(case / p) == sha(base / p)
            np.testing.assert_array_equal(
                g.gauge_peak_m3_s, gauge(base).gauge_peak_m3_s
            )
        vals = np.array(
            [
                l.split()[-2:]
                for l in (case / "runs/pw0.sol").read_text().splitlines()[3::4]
            ],
            float,
        )
        np.testing.assert_array_equal(vals, np.tile([k, c], (315, 1)))
        data, h = audit(
            case,
            name,
            315,
            916,
            "1992-12-31",
            sha(folder / "chanwb.parquet"),
            erodibility=k,
            critical=c,
        )
        np.testing.assert_array_equal(hill, data.hills_kg)
        np.testing.assert_array_equal(data.volume_m3, g.gauge_m3.astype("float32"))
        np.testing.assert_allclose(
            g.sediment_kg, data.outlet_kg, rtol=1e-12, atol=1e-12
        )
        intervals(case, g, fixed)
        gw = check(folder, g, capacity(x, d, "local").to_numpy(), sources, t, f)
        return {
            **h,
            **gw,
            "gw_sha256": sha(case / "runs/gw.channel.toml"),
            "run_sha256": sha(case / "runs/width.toml"),
            "soil_sha256": sha(case / "runs/pw0.sol"),
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(one, cases))
    save(pd.DataFrame(results), dest / (which + "_checks.csv"))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:5]), sys.argv[5])
