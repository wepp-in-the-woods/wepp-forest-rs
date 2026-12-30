"""Reduce archived Cedar histories. No solver, calibration or timing commands."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "r4"))
import observations as obs

RUST = ["A", "B", "M", "D0", "D1"]
MODELS = ["wepp_260430", *RUST]
STAGES = ["r0", "r1", "r2", "r3", "r4", "r4a", "r4c", "r4d"]
INPUTS = set()


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    for name in STAGES:
        stage = ROOT / name
        files = [stage / "evidence.sha256"]
        manifest = stage / "results/outputs.sha256"
        if manifest.exists():
            files.append(manifest)
        for file in files:
            INPUTS.add(file)
            for line in file.read_text().splitlines():
                expected, path = line.split(maxsplit=1)
                assert digest(file.parent / path) == expected, path


def read(stage, name):
    path = ROOT / stage / "results" / name
    INPUTS.add(path)
    return pd.read_csv(path)


def r4(name):
    return read("r4", name + ".csv")


def inventory():
    components = read("r0", "components.csv")
    assert components.groupby("mukey").comppct_r.sum().eq(100).all()
    rock = components[components.outcrop]
    horizons = read("r0", "horizons.csv")
    contacts = read("r0", "restrictions.csv")
    rock = rock.merge(
        horizons[horizons.cokey.isin(rock.cokey)], on="cokey", validate="1:1"
    ).merge(contacts[contacts.cokey.isin(rock.cokey)], on="cokey", validate="1:1")
    assert len(rock) == 5 and rock.hzname.eq("R").all() and rock.ksat_r.isna().all()
    assert rock.reskind.eq("Lithic bedrock").all() and rock.resdept_r.eq(0).all()
    units = read("r0", "units.csv")
    out = rock.merge(units, on="mukey", validate="1:1")
    np.testing.assert_allclose(out.rock * 100, out.comppct_r)
    assert out.pixels.sum() <= units.pixels.sum() == 192583
    assignments = r4("assignments")
    assert len(assignments) == 1904 and assignments.hill.nunique() == 864
    proxy = assignments[assignments.chosen == 61829]
    assert (len(proxy), proxy.hill.nunique()) == (22, 15)
    exposed = assignments[assignments.mapped_rock > 0]
    assert (len(exposed), exposed.hill.nunique()) == (1428, 641)
    assert assignments.mapped_rock.max() == 0.55
    print(
        "Proxy area %",
        100 * proxy.area_m2.sum() / obs.AREA,
        "Mapped ha",
        (assignments.area_m2 * assignments.mapped_rock).sum() / 10000,
    )
    decisions = read("r3", "decisions.csv")
    assert len(decisions) == 1904 and decisions.automatic.eq(0).all()
    return out[
        [
            "mukey",
            "muname",
            "cokey",
            "comppct_r",
            "pixels",
            "mapped_rock_ha",
            "hzname",
            "reskind",
            "resdept_r",
            "cache_cokey",
            "assigned_ofes",
        ]
    ]


def hydrographs():
    # Reconstruct the original 50 + 50 dates before looking at any model contrasts.
    for file in ["daily", "events", "ofes", "event_fit"]:
        INPUTS.add(ROOT / "r0/results" / (file + ".csv"))
    INPUTS.add(ROOT / "r4/observations.py")
    h, w = obs.observations()
    q = read("r4", "daily.csv.gz").pivot(index="date", columns="model", values="q")
    q.index = pd.to_datetime(q.index)
    assert q.index.equals(h.index) and q.notna().all().all()
    np.testing.assert_allclose(q.A, h.GW8, atol=1e-9, rtol=1e-9)
    q = q.join(h[["wepp_260430", "obs", "estimated"]])
    dates = pd.concat(
        [
            q.loc[e["first"] : e["last"]].assign(
                center=date, day=range(-3, 4), autumn=e.autumn, pool=e.pool
            )
            for date, e in w.iterrows()
        ]
    )
    assert (
        len(dates) == dates.index.nunique() == 700 and h.loc[dates.index, "use"].all()
    )
    event_tables = []
    ref = r4("floods")
    for k in ("date", "first", "last"):
        ref[k] = pd.to_datetime(ref[k])
    for m in MODELS:
        checked = obs.fit(h, w, m, q[m])
        old = ref[ref.model == m].set_index("date").sort_index()
        pd.testing.assert_frame_equal(
            checked, old[checked.columns], check_dtype=False, rtol=1e-8, atol=1e-9
        )
        event_tables.append(checked.reset_index())
    events = pd.concat(event_tables, ignore_index=True)
    scores = r4("flood_scores").set_index(["model", "group"])
    paired = r4("paired_events").set_index(["model", "group"])
    results = []
    for m in MODELS:
        e = events[events.model == m].set_index("date")
        base = events[events.model == "A"].set_index("date")
        groups = {
            "autumn": e.autumn,
            "autumn_no_flags": e.autumn & e.estimated.eq(0),
            "other": ~e.autumn,
            "all": e.obs.notna(),
            "early": e.autumn & e.pool.eq("fit"),
            "late": e.autumn & e.pool.eq("validation"),
        }
        for group, mask in groups.items():
            a, b = e[mask], base[mask]
            total = a.obs7.sum() * obs.MM
            sim = a.sim7.sum() * obs.MM
            seven = dates[dates.center.isin(a.index)]
            phase = [
                seven.loc[f, m].sum() * obs.DAY * obs.MM
                for f in [seven.day < 0, seven.day == 0, seven.day > 0]
            ]
            np.testing.assert_allclose(sum(phase), sim)
            row = {
                "model": m,
                "group": group,
                "n": len(a),
                "estimates": a.estimated.sum(),
                "obs_mm": total,
                "sim_mm": sim,
                "volume_pct": 100 * (sim / total - 1),
                "misses": a.miss.sum(),
                "mae": a.mae.mean(),
                "shape": a["shape"].mean(),
                "pre_mm": phase[0],
                "peak_mm": phase[1],
                "post_mm": phase[2],
                "peak_pct": obs.bias(a.obs, a.same),
                "recession_pct": obs.bias(a.obs3, a.sim3),
                "on_day": a.lag.eq(0).sum(),
                "obs_days": a.obs_days.mean(),
                "sim_days": a.sim_days.mean(),
                "volume_better": (abs(a.sim7 - a.obs7) < abs(b.sim7 - b.obs7)).sum(),
                "mae_better": (a.mae < b.mae).sum(),
                "shape_better": (a["shape"] < b["shape"]).sum(),
            }
            if (m, group) in scores.index:
                check = scores.loc[m, group]
                for col in [
                    "volume_pct",
                    "misses",
                    "mae",
                    "shape",
                    "recession_pct",
                    "on_day",
                ]:
                    np.testing.assert_allclose(
                        row[col], check[col], rtol=1e-8, atol=1e-9
                    )
            if (m, group) in paired.index:
                for col in ["volume_better", "mae_better", "shape_better"]:
                    assert row[col] == paired.loc[(m, group), col]
            results.append(row)
    windows = pd.DataFrame(results)
    endpoints = []
    for label, frame in [
        ("all", q[h.use]),
        ("unflagged", q[h.use & h.estimated.eq(0)]),
    ]:
        inside = frame.index.isin(dates.index)
        for part, series in [
            ("flood", frame[inside]),
            ("outside", frame[~inside]),
            ("total", frame),
        ]:
            volumes = series[["obs", *MODELS]].sum() * obs.DAY * obs.MM
            for m in MODELS:
                endpoints.append(
                    {
                        "sample": label,
                        "days": len(series),
                        "part": part,
                        "model": m,
                        "obs_mm": volumes.obs,
                        "sim_mm": volumes[m],
                        "error_mm": volumes[m] - volumes.obs,
                        "bias_pct": 100 * (volumes[m] / volumes.obs - 1),
                        "delta_a_mm": volumes[m] - volumes.A,
                    }
                )
    budget = pd.DataFrame(endpoints)
    for _, p in budget.groupby(["sample", "model"]):
        np.testing.assert_allclose(p.error_mm.iloc[:2].sum(), p.error_mm.iloc[2])
    data = (
        events[events.autumn].pivot(index="date", columns="model", values="sim7")
        * obs.MM
    )
    data["obs"] = (
        events[events.autumn & events.model.eq("A")].set_index("date").obs7 * obs.MM
    )
    omit = []
    for yr in sorted(set(data.index.year)):
        sub = data[data.index.year != yr]
        s = sub.sum()
        omit.append(
            {
                "omitted_peak_year": yr,
                "remaining": len(sub),
                "recovery_pct": 100 * (s.D0 - s.A) / (s.obs - s.A),
                "exposure_mm": s.D0 - s.M,
                "diversion_mm": s.D1 - s.D0,
            }
        )
    return {
        "hydrographs": dates.rename_axis("date").reset_index(),
        "windows": windows,
        "budget": budget,
        "omit_year": pd.DataFrame(omit),
        "events": events[
            [
                "date",
                "model",
                "estimated",
                "autumn",
                "obs",
                "same",
                "best",
                "lag",
                "miss",
                "obs7",
                "sim7",
                "mae",
                "shape",
            ]
        ],
    }


def cases():
    annual = r4("annual")
    assert annual.groupby("model").year.nunique().eq(22).all()
    keys = [
        "surface",
        "lateral",
        "recharge",
        "et",
        "september",
        "november",
        "mean_gw",
        "mean_swe",
        "spring",
        "gauge",
        "hills_t",
        "detached_t",
        "bed_change_t",
        "outlet_t",
    ]
    cases = annual.groupby("model")[keys].mean().loc[RUST]
    audit = r4("audit").set_index("model")
    assert audit.reach_days.eq(8766 * 371).all()
    cases["channel_pct"] = 100 * audit.export_channel_kg / audit.kg
    np.testing.assert_allclose(
        audit.export_hill_kg + audit.export_channel_kg, audit.kg, atol=1e-6
    )
    sed = r4("sediment").set_index("model")
    np.testing.assert_allclose(cases.outlet_t, sed.loc[RUST].total_t / 22)
    flow = r4("flow").query("sample=='all'").set_index("model")
    low = r4("low_weeks").groupby("model")[["obs", "sim"]].mean()
    cases = (
        cases.join(sed[["episodes", "days", "mean_days", "largest_episode_t"]])
        .join(flow[["nse", "kge", "bias_pct", "summer_pct"]])
        .join(low.rename(columns={"obs": "low_obs", "sim": "low_sim"}))
    )
    totals = read("r4", "hill_totals.csv.gz").pivot(
        index="hill", columns="arm", values="wire_kg"
    )
    changes = totals.M - totals.B
    proxy = r4("assignments").query("chosen==61829").hill.unique()
    assert changes[~changes.index.isin(proxy)].eq(0).all()
    print(
        "Proxy largest changes kg over 24 years",
        changes.abs().nlargest(4).index.tolist(),
        changes.nsmallest(4).to_dict(),
        changes.sum(),
    )
    totals["proxy_change_kg"] = changes
    totals["exposure_change_kg"] = totals.D0 - totals.M
    totals["proxy_hill"] = totals.index.isin(proxy)
    assert len(r4("regroup")) == 9
    assert r4("receipts").file_sha.nunique() == 5
    return {
        "cases": cases.reset_index(),
        "sediment_by_hill": totals.reset_index(),
        "audit": audit.reset_index()[
            [
                "model",
                "max_basin_m3",
                "max_network_error_kg",
                "max_class_error_kg",
                "source_residual_kg",
                "max_recharge_error_m3",
                "max_sed_input_error_kg",
            ]
        ],
    }


def prepare(out):
    verify()
    results = {"survey": inventory(), **hydrographs(), **cases()}
    arms = read("r2", "groups.csv").query("group=='candidate' and period=='autumn'")
    assert len(arms) == 5 and arms.hills.eq(68).all()
    results["contacts"] = arms[
        ["arm", "hills", "surface", "lateral", "quick", "delta_area", "higher", "lower"]
    ]
    results["armor"] = read("r3", "groups.csv").query(
        "group=='candidate' and period=='annual'"
    )[["arm", "hills", "L_export", "E_export", "I_export", "lower", "higher"]]
    results["paths"] = read("r2", "pulses.csv").query(
        "arm=='D1' and origin=='cut' and day==7 and event=='1999-11-25' and hill in [149,793]"
    )
    results["costs"] = read("r4d", "summary.csv").iloc[:4]
    results["cover"] = read("r1", "cover_summary.csv").query("group=='dominant'")
    for name, df in results.items():
        assert len(df) and not df.isna().all(axis=1).any()
        df.to_csv(
            out / f"{name}.csv",
            index=False,
            float_format="%.12g",
            date_format="%Y-%m-%d",
        )
    (out / "inputs.sha256").write_text(
        "".join(f"{digest(p)}  {p.relative_to(ROOT)}\n" for p in sorted(INPUTS))
    )
    print("Verified", len(INPUTS), "inputs and", len(results), "tables")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    prepare(Path(sys.argv[1]))
