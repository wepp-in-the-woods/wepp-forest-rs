"""Independent ledger, channel, sediment and observational reductions for the pilot."""

import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from patterns import analyze, loads, save
from pilot import CASES, SED, sha, terrain

sys.path.insert(0, str(SED / "fit"))
from check import DATES, audit, check_sources, gauge, intervals

eq = np.testing.assert_array_equal
near = np.testing.assert_allclose


def ledger(case, tag, x, supply, g):
    ref = tag in ("reference", "foot0")
    table = pq.read_table(
        case
        / "out/interchange"
        / ("reach_groundwater.parquet" if ref else "valley.parquet")
    )
    if not ref:
        assert table.schema.metadata[b"schema"] == b"research-valley-ledger-v1"
    eq(table["reach_id"].to_numpy(), np.tile(x.reach, len(DATES)))
    eq(table["date"].to_numpy(), DATES.to_numpy().astype("datetime64[D]").repeat(315))

    def f(k):
        if ref and k in ("incoming", "outgoing", "network_spill", "mouth"):
            return np.zeros_like(supply)
        a = table[k + "_m3"].to_numpy().reshape(-1, 315)
        assert np.isfinite(a).all() and a.min() >= 0
        return a

    opening, closing, cap = f("opening_shallow"), f("closing_shallow"), f("capacity")
    config = tomllib.loads((case / "runs/gw.channel.toml").read_text())
    _parent, m, n, grad = CASES[tag]
    depths = [r["drainable_depth_m"] for r in config["reaches"]]
    if tag.startswith("foot"):
        assert len(set(depths)) == 1
    near(cap[0], x.length_m * x.width_m * depths, rtol=1e-12)
    near(cap, np.broadcast_to(cap[0], cap.shape), rtol=1e-12)
    if n:
        eq([r["gradient"] for r in config["reaches"]], x[grad])
        assert config["mobility_m_day"] == m and config["steps"] == n
    eq(f("hill_recharge"), supply)
    eq(opening[1:], closing[:-1])
    assert not opening[0].any() and not f("opening_spill")[0].any()
    assert (closing <= cap).all()
    hillspill = f("closing_spill")
    eq(f("opening_spill")[1:], hillspill[:-1])
    eq(f("spill_admitted"), f("opening_spill"))
    assert (hillspill <= supply).all()
    incoming, outgoing, mouth = f("incoming"), f("outgoing"), f("mouth")
    expected = np.zeros_like(incoming)
    for j, k in enumerate(x.downstream):
        if k:
            expected[:, k - 1] += outgoing[:, j]
    near(incoming, expected, atol=1e-10, rtol=2e-13)
    assert not mouth[:, :-1].any() and not outgoing[:, -1].any()
    local, spill, channel = f("spring"), f("network_spill"), f("channel_recharge")
    assert not f("deep_seepage").any() and not g.deep_seepage_m3.any()
    col = pq.read_table(
        case / "out/interchange/chnwb.parquet", columns=["Area (m^2)", "Dp (mm)"]
    )
    near(
        col[0].to_numpy() * col[1].to_numpy() / 1000, channel.ravel(), rtol=26 * 2**-23
    )
    residual = (
        opening
        + supply
        + channel
        + expected
        - outgoing
        - mouth
        - local
        - spill
        - closing
        - hillspill
    )
    near(residual, 0, atol=1e-8)
    gross = (supply + channel).sum()
    release = local + spill + mouth + f("spill_admitted")
    near(gross, release.sum() + closing[-1].sum() + hillspill[-1].sum(), rtol=1e-12)
    output = dict(
        run=tag,
        **{
            key: 100 * a.sum() / gross
            for key, a in [
                ("spring_pct", local),
                ("hillspill_pct", f("spill_admitted")),
                ("network_spill_pct", spill),
                ("mouth_pct", mouth),
            ]
        },
        gross_m3=gross,
        capacity_m3=cap[0].sum(),
        mean_stock_days=opening.sum() / gross,
        no_hill_spill_pct=(
            100 * spill[:, supply.sum(axis=0) == 0].sum() / spill.sum()
            if spill.sum()
            else 0
        ),
        no_hill_capacity_pct=100 * cap[0, supply.sum(axis=0) == 0].sum() / cap[0].sum(),
        channel_m3=channel.sum(),
        terminal_m3=mouth.sum(),
        remaining_m=np.average(x.remaining_m, weights=release.sum(axis=0)),
        hill_spill_reaches=(hillspill.sum(axis=0) > 0).sum(),
        network_spill_reaches=(spill.sum(axis=0) > 0).sum(),
        crossings=outgoing.sum() / gross,
        stock_m3=(closing[-1] + hillspill[-1]).sum(),
        max_reach_error_m3=abs(residual).max(),
        max_day_error_m3=g.basin_residual_m3.abs().max(),
        net_error_m3=g.basin_residual_m3.sum(),
    )
    x[tag + "_release_m3"] = release.sum(axis=0)
    if tag in ("reference", "foot0", "middle", "fast", "foot100", "foot1000"):
        x[tag + "_network_spill_m3"] = spill.sum(axis=0)
        x[tag + "_capacity_m3"] = cap[0]
    return output


def flows(run, q, obs, event, weeks):
    def bias(ix):
        return 100 * (q[ix].sum() / obs[ix].sum() - 1)

    nse = 1 - ((q - obs) ** 2).sum() / ((obs - obs.mean()) ** 2).sum()
    kge = 1 - np.linalg.norm(
        [q.corr(obs) - 1, q.std() / obs.std() - 1, q.mean() / obs.mean() - 1]
    )
    low = np.array([q.loc[row.start : row.end].mean() for row in weeks.itertuples()])
    return {
        "run": run,
        "nse": nse,
        "kge": kge,
        "bias_pct": bias(obs >= 0),
        "may_jun_pct": bias(obs.index.month.isin([5, 6])),
        "summer_pct": bias(obs.index.month.isin([7, 8, 9])),
        "storm_pct": bias(event > 0),
        "floods_pct": bias(event.isin([22, 23])),
        "low_mae": np.mean(abs(low - weeks.observed)),
        "low_mean": low.mean(),
        "peak_m3_s": q.max(),
        "top10_m3_s": q.nlargest(10).mean(),
    }


def main(p, v, z, out):
    out.mkdir(exist_ok=True)
    x = terrain(v / "D100T30/runs")
    supply = check_sources(z)
    x["hill_m3"] = supply.sum(axis=0)
    base = pd.read_csv(
        SED / "fit/results/flow.csv", parse_dates=["date"], index_col="date"
    )
    weeks = pd.read_csv(SED / "fit/results/weeks.csv").query("run=='D100T30'")
    assert len(weeks) == 11
    water = base[["observed", "F", "D60T60"]].copy()
    load = loads()
    eq(load.index, water.index)
    checks = []
    balances = []
    hill = pd.read_csv(v / "D100T30/out/sediment_budget.csv", engine="pyarrow").hills_kg
    for name, (parent, m, n, grad) in CASES.items():
        case = p / name
        for path in (case / "runs").iterdir():
            if path.name != "gw.channel.toml":
                assert sha(path) == sha(v / parent / "runs" / path.name)
        g = gauge(case)
        intervals(case, g)
        data, check = audit(
            case,
            name,
            315,
            916,
            "1992-12-31",
            sha(case / "out/interchange/chanwb.parquet"),
            critical=19,
        )
        eq(hill, data.hills_kg)
        eq(data.volume_m3, g.gauge_m3.astype("float32"))
        near(data.outlet_kg, g.sediment_kg, rtol=1e-12, atol=1e-12)
        budget = ledger(case, name, x, supply, g)
        # The D60T60 comparator uses its own archived sediment and gauge histories.
        prior = gauge(v / parent)
        if name == "reference":
            eq(g.gauge_m3, prior.gauge_m3)
            eq(g.sediment_kg, prior.sediment_kg)
        if name == "summer":
            load["D60T60"] = prior.loc[water.index].sediment_kg / 1000
        water[name] = g.gauge_m3.loc[water.index] / 86400
        load[name] = g.sediment_kg.loc[water.index] / 1000
        cost = (case / "cost.log").read_text().splitlines()[-1].split()
        assert cost[0] == "cost"
        budget.update(
            mobility=m,
            steps=n,
            gradient=grad,
            parent=parent,
            wall_s=float(cost[1]),
            cpu_s=float(cost[2]) + float(cost[3]),
            rss_MiB=int(cost[4]) / 1024,
            detached_t=data.detached_kg.sum() / 1000,
            max_delta_q_m3_s=abs(g.gauge_m3 - prior.gauge_m3).max() / 86400,
            max_delta_t=abs(g.sediment_kg - prior.sediment_kg).max() / 1000,
        )
        checks.append(check)
        balances.append(budget)
        print(name, budget["max_reach_error_m3"], budget["net_error_m3"], flush=True)
    near(load.control, load.reference, rtol=1e-10)
    near(base.D100T30, water.reference, rtol=1e-10)
    near(x.reference_capacity_m3.sum(), x.foot0_capacity_m3.sum(), rtol=1e-12)
    eq(water.zero, water.reference)
    eq(load.zero, load.reference)
    save(x, out / "reaches.csv")
    save(pd.DataFrame(checks), out / "checks.csv")
    save(pd.DataFrame(balances), out / "budget.csv")
    save(
        pd.DataFrame(
            [
                flows(run, q, base.observed, base.event, weeks)
                for run, q in water.items()
            ]
        ),
        out / "flow.csv",
    )
    save(
        pd.DataFrame(
            [
                dict(
                    run=r,
                    fixed_storm_t=y[base.event > 0].sum(),
                    fixed_rest_t=y[base.event == 0].sum(),
                    flood_t=y[base.event.isin([22, 23])].sum(),
                    **{
                        f"largest_{i}d_t": y.rolling(i).sum().max()
                        for i in (1, 3, 7, 30)
                    },
                )
                for r, y in load.items()
            ]
        ),
        out / "windows.csv",
    )
    save(
        pd.concat(
            [
                water[list(CASES)].add_suffix("_m3_s"),
                load[[*CASES, "D60T60"]].add_suffix("_t"),
            ],
            axis=1,
        ).reset_index(),
        out / "daily.csv",
    )
    analyze(load, out)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
