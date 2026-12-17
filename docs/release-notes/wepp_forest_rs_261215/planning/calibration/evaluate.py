"""Compare the two fixed releases, then select a Rust fit using the early dates."""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from grid import BASE, CASES, DIGEST, HERE, cedar_stop, digest, replay, settings

PRE = HERE.parent / "pre-draft"
sys.path.insert(0, str(PRE))
from compare import history, metrics, observations
from routing import score, series

SCORES = ["kge", "nse", "bias_pct"]
FIXED = {"black": "paired", "cedar": "RR"}


def audit(work, staged):
    """Compare every actual trial input to a separate rendering from the originals."""
    rows = []
    for site, cases in CASES.items():
        for case in cases:
            name = Path("runs") / site / case / "runs"
            signature = replay.inputs_hash(work / name)
            assert signature == replay.inputs_hash(staged / name), name
            if case == BASE[site]:
                assert signature == DIGEST[site]
            rows.append(
                {
                    "site": site,
                    "case": case,
                    "files": len(list((work / name).iterdir())),
                    "input_sha256": signature,
                }
            )
    assert len({r["input_sha256"] for r in rows}) == len(rows)
    pd.DataFrame(rows).to_csv(HERE / "inputs.csv", index=False)


def references(site, root, obs):
    """Read both programs from their original gauge comparisons, including warm-up."""
    result = {}
    sources = {
        "BB": root / "run" / site / "beta/beta",
        "RR": root / "run" / site / "rust/rust",
    }
    if site == "black":
        sources["paired"] = sources["RR"]
        sources["RR"] = root / "common/rust/rust"
    routes = pd.read_csv(PRE / "data/routes.csv").set_index(["site", "run"])
    for name, path in sources.items():
        dates, values, sha = series(path, site, "beta" if name == "BB" else "rust")
        assert routes.loc[(site, name), "output_sha256"] == sha
        assert pd.DatetimeIndex(dates).equals(obs.index)
        result[name] = pd.DataFrame(
            {"q": values[:, 0] / 86400, "peak": values[:, 1], "sed": values[:, 2]},
            index=obs.index,
        )
    return result


def check_scores(table, site):
    saved = pd.read_csv(PRE / "data/gauge.csv").set_index(["site", "run"])
    for case in ["BB", "RR"] + (["paired"] if site == "black" else []):
        key = BASE[site] if case == FIXED[site] else case
        a = table.loc[(site, key, "test"), SCORES]
        b = saved.loc[(site, case), SCORES]
        np.testing.assert_allclose(
            a.astype(float), b.astype(float), atol=1e-8, rtol=1e-8
        )


def summarize(work, root, dest, preview):
    assert digest(work / "old") == replay.hashes["old"]
    trials = []
    charts = []
    restart_rows = []
    impact = []
    peaks = []
    omissions = []
    hashes = pd.read_csv(HERE / "inputs.csv").set_index(["site", "case"])
    for site, cases in CASES.items():
        obs = observations(site)
        refs = references(site, root, obs)
        original = refs.pop(FIXED[site])
        pool = refs.copy()
        for case in cases:
            folder = work / "runs" / site / case
            if not (folder / "done").exists() and case != BASE[site]:
                if preview or (site == "cedar" and cedar_stop(folder)):
                    continue
                raise ValueError(f"Unfinished simulation {site}/{case}")
            sim = history(work, site, case, obs.index)
            if case == BASE[site]:
                np.testing.assert_array_equal(
                    sim[["q", "peak", "sed"]].values, original.values
                )
            pool[case] = sim
            for path in folder.glob("interrupted*/water_events.csv"):
                partial = path.read_bytes()
                prefix = partial[: partial.rfind(b"\n") + 1]
                assert (
                    (folder / "routed/water_events.csv").read_bytes().startswith(prefix)
                )
                restart_rows.append((site, case, prefix.count(b"\n") - 1))
            assert len(list((folder / "output").glob("H*.hbp"))) == (
                586 if site == "black" else 864
            )
        if not preview:
            missing = set(cases) - set(pool)
            assert missing == ({"rock1250_kcb1"} if site == "cedar" else set())
        # No later flow or sediment scores participate in selection.
        fit = obs.period == "fit"
        later = obs.period == "test"
        train = {
            k: metrics(t.q[fit], obs.q[fit])["kge"]
            for k, t in pool.items()
            if k in cases
        }
        best = max(train, key=train.get)
        print(site, len(train), "settings", best, "training KGE", train[best])
        for name, sim in pool.items():
            info = {}
            if name in cases:
                folder = work / "runs" / site / name
                assert name in hashes.loc[site].index
                info = dict(
                    **settings(site, name),
                    output_sha256=digest(folder / "routed/water_events.csv"),
                )
            for period, ix in [
                ("fit", fit),
                ("test", later),
                ("unflagged", later & (obs.estimated == 0)),
            ]:
                scores = metrics(sim.q[ix], obs.q[ix])
                ref = score(sim.q[ix].to_numpy(), obs.q[ix].to_numpy())
                np.testing.assert_allclose(
                    [scores[k] for k in SCORES],
                    [ref[k] for k in SCORES],
                    rtol=1e-12,
                    atol=1e-12,
                )
                trials.append(
                    dict(
                        site=site,
                        case=name,
                        selected=name == best,
                        period=period,
                        **info,
                        **scores,
                        peak_m3_s=sim.peak[ix].max(),
                        peak_date=sim.peak[ix].idxmax().date(),
                        flood_peak_m3_s=sim.peak.loc[
                            "1986-03-08" if site == "black" else "1999-11-25"
                        ]
                        if period == "test"
                        else None,
                        sediment_t=sim.sed[ix].sum() / 1000,
                    )
                )
        for period, ix in [("fit", fit), ("test", later)]:
            for year in obs.index.year[ix].unique():
                sample = ix & (obs.index.year != year)
                scores = {
                    k: metrics(pool[k].q[sample], obs.q[sample])["kge"] for k in train
                }
                omissions.append(
                    {
                        "site": site,
                        "period": period,
                        "omitted": year,
                        "highest_kge": max(scores, key=scores.get),
                        "original_kge": scores[BASE[site]],
                        "selected_kge": scores[best],
                    }
                )
        q = pd.DataFrame(
            {
                "gauge": obs.q,
                "beta": pool["BB"].q,
                "original": original.q,
                "refit": pool[best].q,
            }
        ).loc[later]
        for month, r in q.groupby(q.index.month).mean().iterrows():
            charts.append(dict(site=site, window="month", x=month, **r))
        dates = pd.read_csv(PRE / "data/floods.csv")
        dates = dates[(dates.site == site) & (dates.run == "BB")]
        for date, row in q.loc[pd.to_datetime(dates.date)].iterrows():
            charts.append(dict(site=site, window="flood", x=date.date(), **row))
        if site == "black":
            observed = (
                HERE.parents[3]
                / "work-packages/20261214_blackwood_hydrology/observed_peaks.csv"
            )
            for record in pd.read_csv(observed).itertuples():
                if record.date not in q.index:
                    continue
                peaks.append(
                    {
                        "date": record.date,
                        "gauge": record.obs_peak,
                        "beta": pool["BB"].at[pd.Timestamp(record.date), "peak"],
                        "original": original.at[pd.Timestamp(record.date), "peak"],
                        "refit": pool[best].at[pd.Timestamp(record.date), "peak"],
                    }
                )
            assert len(peaks) == 7
            wet = later & (obs.event > 0)
            top = obs.loc[wet].groupby("event").sed.sum().nlargest(2).index
            big = wet & obs.event.isin(top)
            assert big.sum() == 16 and wet.sum() == 89
            for label, part in [
                ("two_largest", big),
                ("other_events", wet & ~big),
                ("outside", later & ~wet),
                ("total", later),
            ]:
                impact.append(
                    {
                        "group": label,
                        "days": part.sum(),
                        "suspended_t": obs.sed[part].sum() / 1000,
                        "beta_t": pool["BB"].sed[part].sum() / 1000,
                        "original_t": original.sed[part].sum() / 1000,
                        "refit_t": pool[best].sed[part].sum() / 1000,
                    }
                )
    print(
        "Restarted histories checked",
        restart_rows,
        "total",
        sum(t[2] for t in restart_rows),
    )
    scores = pd.DataFrame(trials).set_index(["site", "case", "period"])
    for site in CASES:
        check_scores(scores, site)
    for name, df in [
        ("scores", scores.reset_index()),
        ("discharge", pd.DataFrame(charts)),
        ("sediment", pd.DataFrame(impact)),
        ("omit", pd.DataFrame(omissions)),
        ("gauge_peaks", pd.DataFrame(peaks)),
    ]:
        df.to_csv(dest / (name + ".csv"), index=False, float_format="%.12g")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--audit", type=Path, help="independently staged inputs")
    parser.add_argument(
        "--comparison", type=Path, help="pre-draft WQbeta6 and Rust comparisons"
    )
    parser.add_argument(
        "--preview", type=Path, help="write partial results to scratch only"
    )
    args = parser.parse_args()
    if args.preview and args.preview.resolve() == HERE:
        parser.error("Choose a separate directory for preview scores.")
    if args.audit:
        audit(args.work, args.audit)
    if args.comparison:
        summarize(args.work, args.comparison, args.preview or HERE, bool(args.preview))
