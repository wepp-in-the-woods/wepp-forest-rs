"""Daily and event statistics for the GW7 capacity experiment."""

import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from channel import ANCHOR, TRIALS, parameters
from routes import gauge, save, score
from study import BASE, CASES, HERE, PRIOR, capacity, geometry, sha

sys.path.insert(0, str(HERE.parent / "outlet"))
from metrics import evaluate
from reduce import audit, check_gauge, check_sources, ledger


def calc(source, root, dest, names):
    dest.mkdir(exist_ok=True)
    x = geometry(source)
    obs, load, ids, windows = score.observations()
    qo = obs.mean_m3_s.loc[load.index]
    dates = qo.index
    storms = ids > 0
    wy = dates.year + (dates.month >= 10)
    epoch = (wy >= 1984) & (wy <= 1987)
    assert epoch.sum() == 1461
    supply = check_sources(source)
    reference = source / BASE
    for line in (HERE.parent / "spatial/inputs.txt").read_text().splitlines()[:3]:
        filename, digest = line.split()
        assert sha(reference / "runs" / filename) == digest
    daily = pd.DataFrame({"observed": qo, "observed_kg": load, "event": ids})
    budget, checks, rows, events, seasonal = [], [], [], [], []
    for name in names:
        trial = name in TRIALS
        k, c = parameters(x, name)
        case = (source if name in PRIOR else root) / name
        d, t, f, w = {**PRIOR, **CASES}[ANCHOR if trial else name]
        folder = case / "out/interchange"
        g = gauge(case)
        check_gauge(folder, g)
        for file in [
            "width.slp",
            "pw0.str",
            "pw0.man",
            "pw0.cli",
            "pmetpara.txt",
            "chan.inp",
        ]:
            assert sha(case / "runs" / file) == sha(reference / "runs" / file)
        cfg = tomllib.loads((case / "runs/width.toml").read_text())["inputs"]
        assert cfg["channel_sediment"] == {
            "remobilization_share": 1,
            "settling_factor": 0.1 if name == "K2settle" else 1,
        }
        assert cfg["r3_response"] == {
            "settling_exponent": 4 if name == "K2power4" else 0,
            "onset_ratio": 1,
        }
        if not trial:
            for file in ["pw0.sol", "pw0.chn", "width.toml"]:
                assert sha(case / "runs" / file) == sha(reference / "runs" / file)
        else:
            ref = root / ANCHOR
            for file in ["chanwb.parquet", "reach_groundwater.parquet"]:
                assert sha(folder / file) == sha(ref / "out/interchange" / file)
            for field in ["gauge_m3", "gauge_peak_m3_s", "regional_gain_m3"]:
                np.testing.assert_array_equal(g[field], gauge(ref)[field])
        vals = np.array(
            [
                r.split()[-2:]
                for r in (case / "runs/pw0.sol").read_text().splitlines()[3::4]
            ],
            float,
        )
        np.testing.assert_array_equal(vals, np.column_stack([k, c]))
        gw = ledger(folder, f, g, supply, t)
        cap = capacity(x, d, w)
        np.testing.assert_allclose(gw["capacity_m3"], cap.sum(), rtol=1e-12)
        reach = pd.read_parquet(
            folder / "reach_groundwater.parquet",
            columns=["capacity_m3", "closing_spill_m3", "closing_shallow_m3"],
        )
        np.testing.assert_allclose(reach.capacity_m3, np.tile(cap, len(g)), rtol=1e-12)
        spill = reach.closing_spill_m3.sum()
        gross = gw["hill_recharge_m3"] + gw["channel_recharge_m3"]
        data, ch = audit(
            case,
            name,
            315,
            916,
            "1992-12-31",
            sha(folder / "chanwb.parquet"),
            erodibility=k,
            critical=c,
        )
        np.testing.assert_allclose(
            g.sediment_kg, data.outlet_kg, rtol=1e-12, atol=1e-12
        )
        np.testing.assert_array_equal(data.volume_m3, g.routed_m3.astype("float32"))
        if name == BASE:
            fixed = data.hills_kg.copy()
        np.testing.assert_array_equal(data.hills_kg, fixed)
        checks.append(
            dict(
                **ch,
                **gw,
                gw_sha256=sha(case / "runs/gw.channel.toml"),
                max_depth_m=(cap / x.foot).max(),
            )
        )
        q = g.loc[dates].gauge_m3 / 86400
        m = g.loc[dates].sediment_kg
        daily[name] = q
        daily[name + "_kg"] = m
        sediment, event = evaluate(name, m, load, ids, windows)
        for r in event.itertuples():
            loc = ids == r.event
            qm, qr = q[loc], qo[loc]
            events.append(
                {
                    "run": name,
                    "event": r.event,
                    "observed_t": r.observed_kg / 1000,
                    "model_t": r.modeled_kg / 1000,
                    "start": r.start,
                    "end": r.end,
                    "water_pct": qm.sum() / qr.sum() * 100,
                    "peak_obs": qr.max(),
                    "peak_sim": qm.max(),
                    "peak_lag": (qm.idxmax() - qr.idxmax()).days,
                }
            )
        pe = pd.DataFrame(events[-36:])
        for label, sel in [
            ("all", np.ones(len(dates), bool)),
            ("storms", storms),
            ("other", ~storms),
            ("floods", ids.isin([22, 23])),
            ("WY84-87", epoch),
            ("WY86", wy == 1986),
        ]:
            block = data.loc[dates[sel]]
            budget.append(
                {
                    "run": name,
                    "period": label,
                    "days": len(block),
                    "q_Mm3": q[sel].sum() * 0.0864,
                    "obs_Mm3": qo[sel].sum() * 0.0864,
                    "obs_t": load[sel].sum() / 1000,
                    **{
                        v + "_t": block[v + "_kg"].sum() / 1000
                        for v in [
                            "hills",
                            "detached",
                            "outlet",
                            "bed_change",
                            "susp_change",
                            "released",
                            "deposited",
                        ]
                    },
                }
            )
        for label, months in [
            ("OND", [10, 11, 12]),
            ("JFM", [1, 2, 3]),
            ("AMJ", [4, 5, 6]),
            ("JAS", [7, 8, 9]),
        ]:
            ix = dates.month.isin(months)
            seasonal.append(
                {
                    "run": name,
                    "season": label,
                    "obs": qo[ix].mean(),
                    "sim": q[ix].mean(),
                    "bias_pct": 100 * (q[ix].sum() / qo[ix].sum() - 1),
                }
            )
        summer = dates.month.isin([7, 8, 9])

        # Captures the summer decline without taking a log of zero flow.
        def decline(series):
            return np.median(
                [
                    series.loc[f"{y}-07-01" : f"{y}-07-07"].mean()
                    - series.loc[f"{y}-09-23" : f"{y}-09-29"].mean()
                    for y in range(1982, 1993)
                ]
            )

        rows.append(
            dict(
                **sediment,
                **score.flow(q, qo),
                weight=w,
                depth_mm=1000 * cap.sum() / x.local.sum(),
                turnover=t,
                f=f,
                spill_pct=100 * spill / gross,
                regional_pct=100
                * g.loc[dates].regional_gain_m3.sum()
                / g.loc[dates].gauge_m3.sum(),
                low7=q.rolling(7).mean().min(),
                obs_low7=qo.rolling(7).mean().min(),
                decline=decline(q),
                obs_decline=decline(qo),
                summer_bias_pct=100 * (q[summer].sum() / qo[summer].sum() - 1),
                peak_mae=(pe.peak_obs - pe.peak_sim).abs().mean(),
                peak_same=(pe.peak_lag == 0).sum(),
                storm_Mm3=q[storms].sum() * 0.0864,
                obs_storm_Mm3=qo[storms].sum() * 0.0864,
                wy86_pct=100 * m[wy == 1986].sum() / m[epoch].sum(),
                wy86_obs_pct=100 * load[wy == 1986].sum() / load[epoch].sum(),
            )
        )
    daily.to_csv(dest / "daily.csv", index_label="date")
    for label, items in [
        ("scores", rows),
        ("events", events),
        ("seasonal", seasonal),
        ("checks", checks),
        ("budgets", budget),
    ]:
        save(pd.DataFrame(items), dest / (label + ".csv"))
    print(
        pd.DataFrame(rows)[
            [
                "run",
                "joint",
                "low7",
                "spill_pct",
                "storm_Mm3",
                "sim_events_t",
                "sim_outside_t",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    calc(
        *(Path(p).resolve() for p in sys.argv[1:4]),
        sys.argv[4:] or [*PRIOR, *CASES, *TRIALS],
    )
