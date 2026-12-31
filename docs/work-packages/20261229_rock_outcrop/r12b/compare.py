"""Score routed histories against frozen Cedar daily and flood observations."""

import json

import numpy as np
import pandas as pd
from cohort import MM, cases, days, here, observations, out, save, x
from hills import sha
from score import daily_scores, fit, flood_scores
from uncertainty import sensitivity

reference = here.parent / "r12a/results"
flux = {
    "surface": "toe_surface_m3",
    "lateral": "toe_lateral_m3",
    "recharge": "hill_recharge_m3",
    "springs": "spring_m3",
    "spill": "spill_admitted_m3",
    "gauge": "gauge_m3",
    "bed_recharge": "channel_recharge_m3",
}
stocks = ["storage", "swe", "pore", "groundwater"]
pairs = [("C", "U"), ("U", "H"), ("C", "H")]


def read(arm, base):
    d = pd.read_pickle(base / "network/C/flow.pkl")
    assert d.index.equals(days)
    np.testing.assert_array_equal(d.q, d.gauge_m3 / 86400)
    assert (d.deep_seepage_m3 == 0).all() and (d.gauge_m3 >= 0).all()
    water = d[["q", "weather", "swe", "storage", "pore", "et"]].copy()
    for name, col in flux.items():
        water[name] = d[col] * MM
    water["groundwater"] = (d.closing_shallow_m3 + d.closing_spill_m3) * MM
    expected = water.recharge + water.bed_recharge - water.springs - water.spill
    change = water.groundwater - (d.opening_shallow_m3 + d.opening_spill_m3) * MM
    np.testing.assert_allclose(expected, change, atol=1e-10)
    water["gw_change"] = change
    annual = []
    for yr, g in water.loc["1982":].groupby(lambda t: t.year):
        row = {
            "model": arm,
            "year": yr,
            **g[[*flux, "weather", "et", "gw_change"]].sum().to_dict(),
        }
        row.update(
            sept=g.loc[f"{yr}-09-30", "storage"],
            nov=g.loc[f"{yr}-11-30", "storage"],
            mean_swe=g.swe.mean(),
            mean_gw=g.groundwater.mean(),
        )
        annual.append(row)
    return water, pd.DataFrame(annual)


def flood_detail(f, w):
    f = f.copy()
    for col in ("obs7", "sim7", "obs3", "sim3"):
        f[col + "_mm"] = f[col] * MM
    for date, row in f.iterrows():
        week = w.loc[row["first"] : row["last"]]
        for k in (
            "surface",
            "lateral",
            "recharge",
            "springs",
            "spill",
            "weather",
            "et",
        ):
            f.loc[date, k] = week[k].sum()
        f.loc[date, "opening"] = w.at[row["first"] - pd.Timedelta(days=1), "storage"]
    np.testing.assert_allclose(
        f.sim7_mm, [w.loc[r.first : r.last].gauge.sum() for r in f.itertuples()]
    )
    return f


def paired(floods):
    # Delete whole peak years to keep clusters of storms together.
    changes = []
    for sample in ["all", "autumn", "autumn_no_flags", "other"]:
        g = floods
        if sample != "all":
            g = g[g.autumn == (sample != "other")]
        if sample == "autumn_no_flags":
            g = g[g.estimated.eq(0)]
        groups = {k: df.set_index("date") for k, df in g.groupby("model")}
        for a, b in pairs:
            u, v = groups[a], groups[b]
            np.testing.assert_array_equal(u.obs7_mm, v.obs7_mm)
            delta = v.sim7_mm - u.sim7_mm
            close = abs(v.sim7_mm - u.obs7_mm) < abs(u.sim7_mm - u.obs7_mm)
            years = u.index.year.unique()
            omit = []
            for year in years:
                keep = u.index.year != year
                omit.append(100 * delta[keep].sum() / u.obs7_mm[keep].sum())
            changes.append(
                {
                    "sample": sample,
                    "base": a,
                    "trial": b,
                    "n": len(u),
                    "years": len(years),
                    "higher": (delta > 0).sum(),
                    "closer": close.sum(),
                    "mae_better": (v.mae < u.mae).sum(),
                    "peak_day_changed": (v.lag != u.lag).sum(),
                    "rescued": (u.miss & ~v.miss).sum(),
                    "new_miss": (~u.miss & v.miss).sum(),
                    "volume_mm": delta.sum(),
                    "volume_pp": 100 * delta.sum() / u.obs7_mm.sum(),
                    "min_delete_pp": min(omit),
                    "max_delete_pp": max(omit),
                    "largest": delta.abs().idxmax(),
                    "signed_largest_mm": delta.loc[delta.abs().idxmax()],
                }
            )
    return pd.DataFrame(changes)


def closure(water, floods, annual):
    hills = pd.read_csv(out / "hills.csv")
    contrib = pd.read_csv(out / "contributors.csv", parse_dates=["date"])
    for arm in water:
        annual_avg = annual[annual.model == arm].mean(numeric_only=True)
        for k in ("recharge", "surface", "lateral", "sept", "nov"):
            np.testing.assert_allclose(
                np.average(hills[arm + "_" + k], weights=hills.area_m2),
                annual_avg[k],
                rtol=1e-10,
            )
        target = floods[(floods.model == arm) & floods.autumn].set_index("date")
        sums = contrib[contrib.model == arm].groupby("date").sum(numeric_only=True)
        np.testing.assert_allclose(sums, target[sums.columns], rtol=1e-10, atol=1e-10)
        np.testing.assert_allclose(
            target.surface.sum() + target.lateral.sum(),
            np.average(hills[arm + "_autumn"], weights=hills.area_m2),
            rtol=1e-10,
        )
    p = pd.read_csv(out / "arrivals.csv", parse_dates=["date"])
    shift = ((p.H - p.U) * p.area_m2 * MM / 1000).groupby(p.date).sum()
    np.testing.assert_allclose(
        water["H"].weather - water["U"].weather,
        shift.reindex(days, fill_value=0),
        atol=1e-10,
    )
    reference_daily = pd.read_csv(
        reference / "daily.csv.gz", parse_dates=["date"], index_col="date"
    )
    for k in ["C", "H"]:
        np.testing.assert_allclose(water[k].q, reference_daily[k], rtol=1e-10)


def main():
    obs, events = observations()
    daily = obs[["obs", "estimated", "use", "wepp_260430"]].copy()
    scores = []
    metrics = []
    low = []
    histories = {}
    seasons = []
    annual = []
    floods = []
    for k, base in cases.items():
        w, y = read(k, base)
        histories[k] = w
        daily = daily.join(w.add_prefix(k + "_"))
        annual.append(y)
        sc, weeks = daily_scores(k, w.q, obs)
        scores.extend(sc)
        end = pd.to_datetime(weeks["last"])
        means = w.rolling(7).mean().loc[end]
        np.testing.assert_allclose(means.q, weeks.sim)
        weeks["obs_mm_day"] = weeks.obs * 86400 * MM
        for field in (
            "weather",
            "swe",
            "surface",
            "lateral",
            "springs",
            "recharge",
            "bed_recharge",
            "gw_change",
            "gauge",
        ):
            weeks[field] = means[field].to_numpy()
        low.append(weeks)
        f = fit(obs, events, k, w.q)
        floods.append(flood_detail(f, w).reset_index())
        metrics.extend(flood_scores(k, f))
        matched = w[obs.use].copy()
        matched["obs"] = obs.obs
        month = matched.groupby(matched.index.month)
        means = month.mean().rename_axis("month")
        seasons.append(means.assign(model=k, n=month.size()).reset_index())
    annual = pd.concat(annual)
    floods = pd.concat(floods)
    closure(histories, floods, annual)
    extremes = []
    for a, b in pairs:
        for k in histories[a]:
            u = histories[a][k]
            v = histories[b][k]
            diff = v - u
            date = diff.abs().idxmax()
            r = {
                "base": a,
                "trial": b,
                "field": k,
                "date": date,
                "base_value": u.at[date],
                "trial_value": v.at[date],
                "delta": diff.at[date],
            }
            if k not in stocks and k != "q":
                r.update(base_total=u.sum(), trial_total=v.sum())
            extremes.append(r)
    for name, t in [
        ("annual", annual),
        ("monthly", pd.concat(seasons)),
        ("discharge", pd.DataFrame(scores)),
        ("low", pd.concat(low)),
        ("events", floods),
        ("windows", pd.DataFrame(metrics)),
        ("contrasts", paired(floods)),
        ("sensitivity", sensitivity(daily, floods, pairs)),
        ("changes", pd.DataFrame(extremes)),
    ]:
        save(t, name + ".csv")
    save(daily.rename_axis("date").reset_index(), "daily.csv.gz")
    audit = pd.read_csv(x / "C.audit.csv")
    save(audit.assign(model="U", run="R12b-U"), "audit.csv")
    save(pd.read_csv(x / "C.csv").assign(model="U", source="U"), "balances.csv.gz")
    run = json.loads((x / "network/C/main/verified.json").read_bytes())
    run.update(
        model="U",
        binary=sha(x / "retry"),
        revision=(x / "retry.revision").read_text().strip(),
    )
    prior = json.loads((reference / "run.json").read_bytes())
    for key in ["binary", "revision"]:
        assert run[key] == prior[key]
    (out / "run.json").write_text(json.dumps(run, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__
    main()
