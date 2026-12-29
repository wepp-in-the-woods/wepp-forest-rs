"""Calibrate uniform R3 parameters only after the water reduction and audit."""

import shutil
import sys
from pathlib import Path

import pandas as pd

package = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(package / "outlet"), str(package / "calibration"), str(package)]
from baseline import calendar
from metrics import evaluate
from routes import save, score
from run import HERE, sha
from water import gauge, locations

# K multiplier, critical Pa, settling factor, onset Pa, exponent.
SCREEN = {
    "K2": (2, 19, 1, 19, 0),
    "K2power4": (2, 19, 1, 19, 4),
    "K2power8": (2, 19, 1, 19, 8),
    "K2settle": (2, 19, 0.1, 19, 0),
    "K2settle03": (2, 19, 0.03, 19, 0),
    "K1power4": (1, 19, 1, 19, 4),
    "C10power4": (2, 10, 1, 10, 4),
    "C35power4": (2, 35, 1, 35, 4),
    "C50early": (2, 50, 1, 19, 4),
    "C50mixed": (2, 50, 0.1, 50, 4),
    "C65mixed": (2, 65, 0.1, 65, 4),
    "C35mixed": (2, 35, 0.1, 35, 4),
}
REFINE = {
    "C25mixed": (2, 25, 0.1, 25, 4),
    "C42mixed": (2, 42, 0.1, 42, 4),
    "C35factor05": (2, 35, 0.05, 35, 4),
    "C35factor20": (2, 35, 0.2, 35, 4),
    "C35power2": (2, 35, 0.1, 35, 2),
    "C35delay": (2, 35, 0.1, 50, 4),
    "C35K15": (1.5, 35, 0.1, 35, 4),
    "K2settle06": (2, 19, 0.06, 19, 0),
}
GRID = {
    name: (group, values)
    for group, tests in [("screen", SCREEN), ("refine", REFINE)]
    for name, values in tests.items()
}


def selected(w, v):
    result = HERE / "results"
    name = (result / "selected.txt").read_text().strip()
    winner = locations(w, v)[name][0]
    stats = (
        pd.read_csv(result / "water.csv").query("stage!='historical'").set_index("run")
    )
    assert name == stats.joint.idxmax()
    checked = pd.read_csv(result / "water_checks.csv", index_col="run")
    assert set(checked.index) == set(stats.index)
    assert sha(winner / "runs/gw.channel.toml") == checked.loc[name, "gw_sha256"]
    return winner


def stage_sediment(w, v, name):
    dest = v / name
    shutil.copytree(selected(w, v) / "runs", dest / "runs")
    _, (k, c, factor, onset, power) = GRID[name]
    for target in ["pw0.sol", "pw0.chn"]:
        p = dest / "runs" / target
        src = p.read_bytes()
        assert src.count(b"1e-06 19.0") == 315
        p.write_bytes(
            src.replace(
                b"1e-06 19.0", f"{float('%.12g' % (k * 1e-6))} {float(c)}".encode()
            )
        )
    p = dest / "runs/width.toml"
    text = p.read_text()
    for field, val, original in [
        ("settling_factor", factor, 1.0),
        ("onset_ratio", onset / c, 1.0),
        ("settling_exponent", power, 0.0),
    ]:
        old = f"{field} = {original}"
        assert text.count(old) == 1
        text = text.replace(old, f"{field} = {float(val)}")
    p.write_text(text)
    return dest


def main(w, v, dest):
    dest.mkdir(exist_ok=True)
    flow, obs, ids, windows = score.observations()
    archive = pd.read_csv(
        HERE.parent / "outlet/results/daily.csv", index_col="date", parse_dates=["date"]
    )
    control = selected(w, v)
    estimates = []
    events = []
    periods = []
    daily = pd.DataFrame({"observed": obs, "event": ids})
    base = gauge(control)
    for name, (stage, pars) in {
        "F": ("historical", (None,) * 5),
        "control": ("original", (1, 19, 1, 19, 0)),
        **GRID,
    }.items():
        if name == "F":
            values = archive.F
        else:
            case = control if name == "control" else v / name
            g = gauge(case)
            assert g.gauge_m3.equals(base.gauge_m3)
            values = g.sediment_kg.loc[obs.index]
            mass = pd.read_csv(case / "out/sediment_budget.csv", engine="pyarrow")
            calendar(mass, g.index, "day")
            mass = mass.loc[obs.index]
            for period, mask in [
                ("all", ids >= 0),
                ("events", ids > 0),
                ("outside", ids == 0),
                ("floods", ids.isin([22, 23])),
            ]:
                s = mass.loc[mask].sum()
                periods.append(
                    {
                        "run": name,
                        "period": period,
                        "observed_t": obs[mask].sum() / 1000,
                        "model_t": s.outlet_kg / 1000,
                        "hills_t": s.hills_kg / 1000,
                        "fresh_t": s.detached_kg / 1000,
                        "pickup_t": s.released_kg / 1000,
                        "deposit_t": s.deposited_kg / 1000,
                        "stock_change_t": (s.detached_kg + s.hills_kg - s.outlet_kg)
                        / 1000,
                        "q_Mm3": g.loc[obs.index[mask], "gauge_m3"].sum() / 1e6,
                        "obs_Mm3": flow.loc[obs.index[mask], "mean_m3_s"].sum()
                        * 0.0864,
                    }
                )
        daily[name] = values
        result, event = evaluate(name, values, obs, ids, windows)
        estimates.append(
            {
                **result,
                "stage": stage,
                **dict(
                    zip(
                        ["k", "critical_pa", "settling", "onset_pa", "power"],
                        pars,
                        strict=True,
                    )
                ),
            }
        )
        events.append(event)
    out = pd.DataFrame(estimates)
    for key, df in [
        ("sediment", out),
        ("events", pd.concat(events)),
        ("ledger", pd.DataFrame(periods)),
        ("loads", daily.rename_axis("date").reset_index()),
    ]:
        save(df, dest / (key + ".csv"))
    print(
        out.sort_values("objective")[
            [
                "run",
                "objective",
                "hit",
                "sim_events_t",
                "sim_outside_t",
                "floods_t",
                "daily_nse",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
