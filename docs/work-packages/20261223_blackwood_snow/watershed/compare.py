"""Compare four fitted watershed histories on the same dates as the original trial."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from render import archived
from verify_hills import BASIN, FIT, MODES, selection

# isort: split
from evaluate import (
    REF,
    account,
    flow,
    matched_budgets,
    observations,
    read,
    scores,
    sediment,
    trial_outlet,
    window,
    write,
)
from hills import DATES

FITTED = ["RD", "HD", "RS", "HS"]
# D and S retain the S12 meaning. Z marks the original zero-offset hourly trial.
ORIGINAL = {"HD": "ZD", "HS": "ZS"}


def control(df):
    return df.assign(model=df.model.replace(ORIGINAL))


def verify_original(dest, table):
    """Check every historical value retained in the joint scores."""
    old = control(pd.read_csv(BASIN / f"{table}.csv"))
    new = pd.read_csv(dest / f"{table}.csv")
    new = new[new.model.isin(old.model)]
    keys = [c for c in ("model", "period", "pool", "rank", "year", "n") if c in old]
    pd.testing.assert_frame_equal(
        old.sort_values(keys, ignore_index=True),
        new.sort_values(keys, ignore_index=True),
        rtol=1e-9,
        atol=1e-9,
    )


def combine_grids(root, dest):
    old = pd.read_csv(BASIN / "grids.csv")
    keys = [c for c in old if not c.startswith(("HD", "HS"))]
    result = old.rename(columns=lambda c: "Z" + c[1:] if c.startswith("H") else c)
    for rule in selection():
        df = pd.read_csv(root / rule / "analysis/grids.csv")
        pd.testing.assert_frame_equal(df[keys], old[keys])
        for c in df.columns.difference(keys):
            result[rule[0] + c[1:]] = df[c]
    write(dest, "grids", result)


def contrast(series, name, units):
    for left, right in [
        ("RD", "D"),
        ("HD", "ZD"),
        ("HD", "D"),
        ("HD", "RD"),
        ("HS", "RS"),
        ("RS", "RD"),
        ("HS", "HD"),
        ("RD", "F"),
        ("HD", "F"),
    ]:
        a, b = series[left], series[right]
        delta = a - b
        i = delta.abs().idxmax()
        yield {
            "left": left,
            "right": right,
            "quantity": name,
            "units": units,
            "date": i.date(),
            "left_value": a[i],
            "right_value": b[i],
            "difference": delta[i],
            "left_total": a.sum() if name != "swe" else None,
            "right_total": b.sum() if name != "swe" else None,
            "mean_difference": delta.mean(),
        }


def flood_errors(dest):
    records = pd.read_csv(dest / "events.csv")
    rows = []
    for (model, pool), events in records.groupby(["model", "pool"]):
        for n in (20, 50):
            selected = events[events["rank"] <= n]
            diff = (selected.sim_7d_m3 - selected.obs_7d_m3) / 1e6
            rows.append(
                {
                    "model": model,
                    "pool": pool,
                    "n": n,
                    "over_count": (diff > 0).sum(),
                    "over_Mm3": diff.clip(lower=0).sum(),
                    "under_Mm3": diff.clip(upper=0).sum(),
                    "total_abs_Mm3": diff.abs().sum(),
                    "largest_over": selected.loc[diff.idxmax(), "date"]
                    if diff.max() > 0
                    else None,
                    "largest_under": selected.loc[diff.idxmin(), "date"]
                    if diff.min() < 0
                    else None,
                }
            )
    write(dest, "flood_errors", rows)


def annual_phase(daily, dest):
    rows = []
    for model in FITTED:
        for season, months in [
            ("annual", range(1, 13)),
            ("Nov-Dec", [11, 12]),
            ("Jan-Mar", [1, 2, 3]),
            ("Apr-Jul", [4, 5, 6, 7]),
        ]:
            t = daily[daily.index.month.isin(months)]
            keys = ["p", "rain", "snow", "liquid"]
            sums = {key: t[f"{model}_{key}"].sum() / 44 for key in keys}
            rows.append(
                dict(
                    model=model,
                    period=season,
                    **sums,
                    snow_pct=100 * sums["snow"] / sums["p"],
                )
            )
    write(dest, "phase", rows)


def transfer(dest):
    """Compare all nine station scores using the archived simulation records."""
    base = archived(BASIN / "phase.html")
    fit = archived(FIT / "fit.html")
    assert base["flow"]["date"] == fit["date"]
    dates = pd.to_datetime(fit["date"])
    mask = (dates >= "1982-10-01") & (dates <= "2025-09-30")
    assert mask.sum() == 15706
    pairs = []
    for pair in fit["pairs"]:
        site, hill = pair["site"], pair["hill"]
        if site == 428:
            continue
        tag = "site" + str(site)
        assert fit[tag]["obs_swe"] == base[tag]["obs_swe"]
        obs = np.asarray(fit[tag]["obs_swe"], dtype=float)[mask]
        name = "hill" + str(hill)
        sims = {m: fit[name][m + "_swe"] for m in FITTED}
        sims.update({m: base[name][m + "_swe"] for m in "DSF"})
        for m in "DS":
            sims["Z" + m] = base["phase"][m + str(hill)]["swe"]
        for m, values in sims.items():
            v = flow(np.asarray(values)[mask], obs)
            pairs.append(
                {
                    "site": site,
                    "hill": hill,
                    "model": m,
                    "joint": v["joint"],
                    "rmse_mm": v["rmse_m3_s"],
                }
            )
    daily = pd.DataFrame(pairs)
    daily = daily.groupby(["model", "site"])[["joint", "rmse_mm"]].mean()
    totals = daily.groupby("model").mean()
    for r in fit["optima"]:
        np.testing.assert_allclose(
            totals.at[r["rule"][0] + "D", "joint"], r["joint"], atol=1e-10, rtol=0
        )
    write(dest, "transfer", totals.reset_index())


def collect_checks(root, dest):
    checks = []
    for rule in selection():
        for mode in MODES:
            folder = root / rule / "analysis"
            df = pd.read_csv(folder / f"{mode}-checks.csv")
            assert len(df) == 601 and df.ofes.sum() == 2335
            checks.append(df.assign(model=rule[0] + mode))
    checks = pd.concat(checks)
    station = pd.read_csv(FIT / "balances.csv")
    pairs = station.merge(checks, on=["model", "hill"], validate="one_to_one")
    assert len(pairs) == 16 and pairs.hbp_sha256.equals(pairs.pass_sha256)
    write(dest, "checks", checks)


def evaluate(archive, original_hp, root):
    dest = root / "results"
    dest.mkdir(exist_ok=True)
    collect_checks(root, dest)
    transfer(dest)
    gauge, loads, events, windows = observations()
    q = read(REF / "daily.csv").join(read(BASIN / "daily.csv").rename(columns=ORIGINAL))
    assert q.index.equals(gauge.index) and q.estimated.equals(gauge.estimated)
    np.testing.assert_allclose(q.obs, gauge.mean_m3_s, rtol=1e-11)
    intervals = pd.read_csv(BASIN / "water.csv").query(
        "model == 'D' and period == 'interval'"
    )
    histories = {"F": archive / "F.csv"}
    outlets = {"F": archive / "F25/p120_t15.csv"}
    runs, audits, budgets = [], [], []
    for mode, name in MODES.items():
        histories[mode] = archive / f"{mode}.csv"
        histories["Z" + mode] = original_hp / f"analysis/{mode}.csv"
        outlets[mode] = archive / f"P25/full/{name}.csv"
        outlets["Z" + mode] = original_hp / f"full/{name}.csv"
        for rule in selection():
            m = rule[0] + mode
            work = root / rule
            histories[m] = work / f"analysis/{mode}.csv"
            outlets[m] = work / f"full/{name}.csv"
            check = trial_outlet(work, name)
            assert check["min_volume_minus_peak_halfstep_m3"] >= 0
            sha = (work / "analysis" / f"{mode}-inputs.sha256").read_text().strip()
            runs.append(dict(model=m, input_sha256=sha, **check))
            q[m] = read(outlets[m]).volume_m3 / 86400
            ledger = account(work / "full" / name, read(histories[m]), q, m)
            for field in (
                "snow_rem",
                "hill_rem",
                "gw_rem",
                "pass_delta",
                "base_gap",
                "c_snow_rem",
                "c_rem",
                "routing_m3",
                "reported_routing_m3",
                "unmet",
                "error",
            ):
                s = ledger[field]
                day = s.abs().idxmax()
                audits.append(
                    {
                        "model": m,
                        "quantity": field,
                        "date": day.date(),
                        "signed_at_date": s[day],
                        "full_sum": s.sum(),
                    }
                )
            for row in intervals.itertuples():
                budgets.append(dict(model=m, **window(ledger.loc[row.start : row.end])))
    write(dest, "runs", runs)
    write(dest, "audit", audits)
    write(dest, "budgets", budgets)
    matched_budgets(archive, dest, q, budgets, histories)
    scores(q, dest, list(histories))
    flood_errors(dest)

    summaries, by_event = [], []
    full = {}
    for model, path in outlets.items():
        raw = read(path)
        assert raw.index.equals(DATES)
        np.testing.assert_allclose(
            raw.loc[q.index, "volume_m3"] / 86400, q[model], rtol=1e-10
        )
        summary, measured = sediment(
            raw.loc[loads.index, "export_kg"], loads, events, windows
        )
        summaries.append(dict(model=model, **summary))
        by_event.append(measured.assign(model=model))
        full[model] = raw.join(
            read(histories[model])[["precip", "liquid", "swe", "delivery"]]
        )
    write(dest, "sediment", summaries)
    write(dest, "loads", pd.concat(by_event))
    for table in ["sediment", "means", "scores", "events", "floods", "years", "water"]:
        verify_original(dest, table)
    differences = []
    for field, units in [
        ("volume_m3", "m3"),
        ("export_kg", "kg"),
        ("precip", "mm"),
        ("liquid", "mm"),
        ("swe", "mm"),
        ("delivery", "mm"),
    ]:
        series = pd.DataFrame({m: rows[field] for m, rows in full.items()})
        assert series.index.equals(DATES) and np.isfinite(series).all().all()
        differences.extend(contrast(series, field, units))
    write(dest, "differences", differences)
    split = read(root / "HP/analysis/partition.csv")
    assert split.index.equals(q.index)
    daily = q[FITTED].copy()
    for model in FITTED:
        code = model[1] if model.startswith("R") else model
        for field in ("p", "snow", "rain", "liquid", "swe"):
            daily[model + "_" + field] = split[code + "_" + field]
        np.testing.assert_allclose(
            daily[model + "_swe"], full[model].loc[q.index, "swe"], rtol=1e-9
        )
    annual_phase(daily, dest)
    write(dest, "daily", daily.reset_index())
    combine_grids(root, dest)


if __name__ == "__main__":
    evaluate(*(Path(x) for x in sys.argv[1:]))
