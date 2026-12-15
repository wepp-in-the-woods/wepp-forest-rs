"""Select parameters on early events and score the frozen fits on later events."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from trial import here, sites

# trial registers the sibling calibration package.
# isort: split
from score import metrics

source = here.parent / "20261214_residue_validation"
hydro = {
    "10336660": {"k85": (0.85, 1), "k75": (0.75, 1)},
    "14139800": {"k110": (1.1, 1), "k120": (1.2, 1)},
}
shear = {"10336660": [10, 15, 25, 35, 50], "14139800": [70, 100, 130, 145, 170]}
for station, (_, kc, _, _, _) in sites.items():
    hydro[station] = {
        "current": (kc, 1),
        **hydro[station],
        "rock50": (kc, 0.5),
        "rock25": (kc, 0.25),
    }


def observations(site):
    d = pd.read_csv(source / (site + ".csv"), index_col=0, parse_dates=[0])
    a = d.loc["1982":].dropna(subset=["obs_sed"]).copy()
    assert (
        a.index.equals(pd.date_range("1982-01-01", a.index.max()))
        and a.obs_q.notna().all()
    )
    a["period"] = np.where(a.index.year <= sites[site][-1], "fit", "test")
    # Preserve the comparison's fixed event definitions, including ties.
    high = a.obs_sed >= a.obs_sed.quantile(0.95)
    w = high | high.shift(1, fill_value=False) | high.shift(-1, fill_value=False)
    a["event"] = (w & ~w.shift(1, fill_value=False)).cumsum().where(w, 0)
    assert a.event.max() == {"10336660": 36, "14139800": 29}[site]
    assert a[a.event > 0].groupby("event").period.nunique().eq(1).all()
    return a


def model(root, site, invalid=None):
    data = pd.read_csv(root / "routed/water_events.csv")
    ref = pd.read_csv(source / (site + ".csv"), index_col=0, parse_dates=[0])
    assert np.array_equal(data.year, ref.index.year) and np.array_equal(
        data.day, ref.index.dayofyear
    )
    assert data.element.eq(sum(sites[site][i] for i in [0, 3])).all()
    data.index = ref.index
    sim = pd.DataFrame(
        {
            "q": data.volume_m3 / 86400,
            "peak": data.peak_m3_s,
            "sed": data.outlet_sediment_kg,
        }
    )
    assert np.isfinite(data.values).all() and (sim[["q", "peak"]].values >= 0).all()
    negative = (
        data[["inlet_sediment_kg", "outlet_sediment_kg", "detached_kg", "deposited_kg"]]
        < 0
    ).any(axis=1)
    if negative.any():
        assert (
            invalid is not None
            and site == "10336660"
            and root.name in ("tau10", "control10")
        )
        invalid.append(data[negative].assign(site=site, trial=root.name).reset_index())
    else:
        assert (sim.sed >= 0).all()
    return sim


def summarize(site, name, obs, sim, params):
    d = obs.join(sim)
    assert d.sed.notna().all()
    w = d[d.event > 0].copy()
    w["date"] = w.index
    ev = w.groupby("event").agg(
        start=("date", "min"),
        end=("date", "max"),
        days=("date", "size"),
        observed_kg=("obs_sed", "sum"),
        simulated_kg=("sed", "sum"),
        observed_q=("obs_q", "mean"),
        simulated_q=("q", "mean"),
        peak_day=("obs_sed", "idxmax"),
    )
    ratio = ev.simulated_kg / ev.observed_kg
    ev["error_pct"] = (ratio - 1) * 100
    ev["hit"] = ratio.between(0.5, 1.5)
    water = metrics(d.q, d.obs_q)
    # Zero predicted load has infinite absolute log error. Keep that event.
    with np.errstate(divide="ignore"):
        loss = np.abs(np.log(ratio))
    row = {
        "site": site,
        "trial": name,
        "period": d.period.iloc[0],
        "kcb": params[0],
        "rock_factor": params[1],
        "shear_pa": params[2],
        "days": len(d),
        "q_kge": water["kge"],
        "q_nse": water["nse"],
        "q_bias_pct": water["bias_pct"],
        "event_q_bias_pct": 100 * (w.q.sum() / w.obs_q.sum() - 1),
        "events": len(ev),
        "hits": ev.hit.sum(),
        "low": (ratio < 0.5).sum(),
        "high": (ratio > 1.5).sum(),
        "median_abs_log_ratio": np.median(loss),
        "observed_event_kg": w.obs_sed.sum(),
        "simulated_event_kg": w.sed.sum(),
        "event_bias_pct": 100 * (w.sed.sum() / w.obs_sed.sum() - 1),
        "event_mae_kg": (ev.simulated_kg - ev.observed_kg).abs().mean(),
        "observed_all_kg": d.obs_sed.sum(),
        "simulated_all_kg": d.sed.sum(),
        "all_bias_pct": 100 * (d.sed.sum() / d.obs_sed.sum() - 1),
    }
    return row, ev.reset_index().assign(site=site, period=d.period.iloc[0], trial=name)


def export(df, path):
    df.to_csv(path, index=False, float_format="%.12g")


def select_water(v, work, site):
    folder = work / site
    obs = observations(site)
    fit = obs[obs.period == "fit"]
    candidates = {}
    for name, p in hydro[site].items():
        root = v / f"{site}_current" if name == "current" else folder / name
        a = model(root, site)
        if name == "current":
            assert np.allclose(a.loc[obs.index].q, obs.current_q, rtol=1e-10, atol=0)
            assert np.allclose(
                a.loc[obs.index].sed, obs.current_sed, rtol=1e-10, atol=0
            )
        row, _ = summarize(site, name, fit, a, (*p, sites[site][2]))
        candidates[name] = (row, root)
    winner = max(candidates, key=lambda name: candidates[name][0]["q_kge"])
    if (folder / "chosen").exists():
        assert (folder / "chosen").resolve() == candidates[winner][1].resolve()
    else:
        (folder / "chosen").symlink_to(candidates[winner][1], target_is_directory=True)
    print(site, winner, flush=True)
    export(pd.DataFrame([t[0] for t in candidates.values()]), folder / "water.csv")
    return winner


def choose(folder, site, flow, water_name, fit, original, prefix, rows, invalid):
    candidates = {original: flow}
    for s in shear[site]:
        prior = len(invalid)
        sim = model(folder / f"{prefix}{s}", site, invalid)
        assert sim[["q", "peak"]].equals(flow[["q", "peak"]])
        if len(invalid) > prior:
            # Audit the excluded parameter, keeping all invalid days in the ledger.
            # Audit the training rank only. Never include in selection.
            part = fit.join(sim)
            sums = part[part.event > 0].groupby("event")[["obs_sed", "sed"]].sum()
            invalid[-1]["fit_hits_before_exclusion"] = (
                (sums.sed / sums.obs_sed).between(0.5, 1.5).sum()
            )
            invalid[-1]["fit_median_abs_log_ratio"] = np.median(
                np.abs(np.log(sums.sed / sums.obs_sed))
            )
            continue
        candidates[s] = sim
    rank = {}
    for s, sim in candidates.items():
        name = water_name if s == original else f"{prefix}{s}"
        score, _ = summarize(site, name, fit, sim, (*hydro[site][water_name], s))
        rank[s] = (-score["hits"], score["median_abs_log_ratio"], abs(s - original))
        if s != original:
            rows.append(score)
    selected = min(rank, key=rank.get)
    return selected, candidates[selected]


def evaluate(v, work, out):
    invalid = []
    all_events = []
    rows = []
    choices = []
    changes = []
    for site, (_, _, original, _, _) in sites.items():
        folder = work / site
        best = select_water(v, work, site)
        obs = observations(site)
        fit, test = obs[obs.period == "fit"], obs[obs.period == "test"]
        base = model(v / f"{site}_current", site)
        fixed = model(folder / "chosen", site)
        water = pd.read_csv(folder / "water.csv")
        rows.extend(water.to_dict("records"))
        selected, calibrated = choose(
            folder, site, fixed, best, fit, original, "tau", rows, invalid
        )
        control_s, control = choose(
            folder, site, base, "current", fit, original, "control", rows, invalid
        )
        choices.append(
            {
                "site": site,
                "flow_trial": best,
                "kcb": hydro[site][best][0],
                "rock_factor": hydro[site][best][1],
                "shear_pa": selected,
                "shear_only_pa": control_s,
            }
        )
        for name, sim, pars in [
            ("baseline", base, (*hydro[site]["current"], original)),
            ("hydrology", fixed, (*hydro[site][best], original)),
            ("shear_only", control, (*hydro[site]["current"], control_s)),
            ("calibrated", calibrated, (*hydro[site][best], selected)),
        ]:
            for sample in (fit, test):
                score, events = summarize(site, name, sample, sim, pars)
                rows.append(score)
                all_events.append(events)
        for key in base:
            x, y = base[key], calibrated[key]
            dt = (y - x).abs().idxmax()

            def total(z, key=key):
                if key == "peak":
                    return z.max()
                return z.sum() * (86400 if key == "q" else 1)

            changes.append(
                {
                    "site": site,
                    "variable": key,
                    "current": total(x),
                    "calibrated": total(y),
                    "date": dt,
                    "current_day": x[dt],
                    "calibrated_day": y[dt],
                }
            )
        export(
            base.add_prefix("current_")
            .join(fixed.add_prefix("flowfit_"))
            .join(control.add_prefix("shearfit_"))
            .join(calibrated.add_prefix("calibrated_"))
            .join(obs[["obs_q", "obs_sed", "event", "period"]])
            .reset_index(),
            out / (site + ".csv"),
        )
    for name, table in [
        ("invalid", pd.concat(invalid)),
        ("events", pd.concat(all_events)),
        ("scores", pd.DataFrame(rows)),
        ("settings", pd.DataFrame(choices)),
        ("totals", pd.DataFrame(changes)),
    ]:
        export(table, out / (name + ".csv"))


if __name__ == "__main__":
    v, work = (Path(s).resolve() for s in sys.argv[1:3])
    if sys.argv[3] in sites:
        select_water(v, work, sys.argv[3])
    else:
        evaluate(v, work, Path(sys.argv[3]))
