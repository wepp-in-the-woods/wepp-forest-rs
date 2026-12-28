"""Score full histories against the D7b Cedar gauge and fixed event windows."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from campaign import HERE, SOILS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluate as ev

ALL = "1982–2003"
AREA = 19_258_143.32
MM = 86400 * 1000 / AREA
CASES = {
    s + suffix: (k, a, b)
    for s, (k, a) in SOILS.items()
    for suffix, b in [("", 0.12), ("04", 0.04)]
}
PAIRS = ["map_multiplier", "anisotropy", "bfcoeff"]
EVENTS = ["1994-10-27", "1999-11-25"]


def effects(summary):
    """Average the matched changes and keep all four component contrasts."""
    out = []
    for j, name in enumerate(PAIRS):
        for i, params in CASES.items():
            if params[j] != CASES["map"][j]:
                continue
            other = next(
                k
                for k, p in CASES.items()
                if [r for r in range(3) if p[r] != params[r]] == [j]
            )
            delta = summary.loc[other] - summary.loc[i]
            out.append(dict(factor=name, start=i, end=other, **delta))
    return pd.DataFrame(out)


def pooled(q, land, add):
    sel = q.loc["1982":"2003-09-29"]
    assert (
        len(sel) == 7942 and not sel.isna().any().any() and sel.estimated.sum() == 304
    )
    for key in land:
        for mask, z in (("all", sel), ("measured", sel[sel.estimated == 0])):
            for step, v in (("daily", z), ("monthly", z.resample("MS").mean())):
                add(
                    "fit",
                    period=ALL,
                    model=key,
                    mask=mask,
                    step=step,
                    n=len(v),
                    estimated=z.estimated.sum(),
                    **ev.skill(v[key], v.obs),
                )
        if key != "map":
            contrast = next(ev.bootstrap(sel, ["map", key]))
            add("uncertainty", model=key, period=ALL, **contrast)
    for key in ["obs", *land]:
        for month in range(1, 13):
            complete = sel.loc[:"2002"]
            dates = complete.index[complete.index.month == month]
            row = {"model": key, "month": month, "q": sel.loc[dates, key].mean()}
            if key != "obs":
                x = land[key].loc[dates]
                row.update({c: x[c].sum() / 21 for c in ev.FLUX})
                row.update({c: x[c].mean() for c in ev.STOCK})
            add("cycle", **row)


def summarize(data, land, q):
    scores = pd.DataFrame(data["fit"])
    fits = scores.query(
        "period == @ALL and mask == 'all' and step == 'daily'"
    ).set_index("model")
    events = pd.DataFrame(data["events"])
    dry = (
        q.index.month.isin([8, 9])
        & (q.index.day > 7)
        & (q.estimated.rolling(8).sum() == 0)
        & (land["map"].liquid.rolling(7).max() == 0)
    )
    dry &= (q.index >= "1982-01-01") & (q.index <= "2003-09-29")
    assert dry.sum() == 284
    for k in ["obs", *land]:
        initial = q[k].shift(7)
        good = dry & (initial > 0)
        data["dry"].append(
            {
                "period": ALL,
                "model": k,
                "windows": int(dry.sum()),
                "end_m3s": q.loc[dry, k].median(),
                "positive_starts": int(good.sum()),
                "retained_pct": 100 * (q.loc[good, k] / initial[good]).median(),
            }
        )
    rows = []
    for key, x in land.items():
        y = x.loc["1982":"2002"]
        z = events.loc[events.model == key]
        assert len(z) == 100 and z.date.nunique() == 100
        peak = ev.ref.reduction(z)
        # Post hoc decomposition of the original daily NSE numerator.
        errors = (q[key] - q.obs).loc["1982":"2003-09-29"]
        at_peak = errors.index.isin(pd.to_datetime(z.date))
        assert at_peak.sum() == 100
        for group, subset in (
            ("peak dates", errors[at_peak]),
            ("other days", errors[~at_peak]),
        ):
            data.setdefault("squared", []).append(
                {
                    "model": key,
                    "sample": group,
                    "days": len(subset),
                    "sse": (subset**2).sum(),
                    "rmse": np.sqrt((subset**2).mean()),
                }
            )
        for season, group in [
            ("all", z),
            ("Oct–Nov", z[pd.to_datetime(z.date).dt.month.isin([10, 11])]),
        ]:
            data.setdefault("floods", []).append(
                dict(model=key, season=season, n=len(group), **ev.ref.reduction(group))
            )
        data.setdefault("recharge", []).append(
            {
                "model": key,
                "mean_mm_day": y.deep.mean(),
                "max_mm_day": y.deep.max(),
                "jan_may_mm_day": y.deep[y.index.month <= 5].mean(),
                "daily_cv_pct": 100 * y.deep.std() / y.deep.mean(),
                "base_cv_pct": 100 * y.base.std() / y.base.mean(),
                "storage_mm": y.gw.mean(),
            }
        )
        annual = {k: y[k].sum() / 21 for k in ev.FLUX}
        row = dict(
            model=key,
            **dict(zip(PAIRS, CASES[key])),
            **fits.loc[key, ["nse", "kge", "joint", "bias_pct", "rmse"]],
            **annual,
            base_pct=100 * annual["base"] / annual["delivery"],
            sept=y.soil[y.index.month == 9].mean(),
            dry_q=x.q[dry].median(),
            nov_q=y.q[y.index.month == 11].mean(),
            apr_q=y.q[y.index.month == 4].mean(),
            peak_bias_pct=peak["best_pct"],
            week_bias_pct=peak["week_pct"],
            missed=peak["missed"],
        )
        for day in z.date:
            t = pd.Timestamp(day)
            date = t.date().isoformat()
            if date in EVENTS:
                row["q" + date[:4]] = x.q.at[t]
            week = x.loc[t - pd.Timedelta(3, "D") : t + pd.Timedelta(3, "D")]
            data.setdefault("storms", []).append(
                dict(
                    model=key,
                    date=date,
                    obs=q.obs.at[t],
                    sim=x.q.at[t],
                    opening_soil=x.soil.at[t - pd.Timedelta(4, "D")],
                    opening_swe=x.swe.at[t - pd.Timedelta(4, "D")],
                    soil_change=week.soil.iloc[-1]
                    - x.soil.at[t - pd.Timedelta(4, "D")],
                    carry_change=week.carry.iloc[-1]
                    - x.carry.at[t - pd.Timedelta(4, "D")],
                    week_gauge_mm=q.obs.loc[week.index].sum() * MM,
                    week_sim_mm=week.q.sum() * MM,
                    **{c: week[c].sum() for c in ev.FLUX},
                )
            )
        rows.append(row)
    return pd.DataFrame(rows)


def score(root, out):
    out.mkdir(exist_ok=True)
    data = {}

    def add(table, **r):
        data.setdefault(table, []).append(r)

    land = {}
    for name in CASES:
        folder = root / "checks" / name
        stats = json.loads((folder / "summary.json").read_text())
        assert (stats["days"], stats["hills"], stats["ofes"]) == (8766, 864, 1904)
        assert abs(stats["area"] - AREA) < 0.01
        add("closure", model=name, **stats)
        x = pd.read_parquet(folder / "all.parquet")
        assert (
            np.isfinite(x).all().all()
            and (
                x[["base", "gw", "deep", "q", "soil", "swe", "surface", "lateral"]] >= 0
            )
            .all()
            .all()
        )
        land[name] = x
    q = ev.gauge("cedar").reindex(land["map"].index)
    daily = q.copy()
    for key, x in land.items():
        assert x.index.equals(q.index)
        q[key] = daily[key] = x.q
        daily[key + "_base"] = x.base
        for col in (
            "liquid",
            "precip",
            "swe",
            "soil",
            "surface",
            "lateral",
            "deep",
            "et",
        ):
            if key.endswith("04"):
                np.testing.assert_array_equal(x[col], land[key[:-2]][col])
            else:
                daily[key + "_" + col] = x[col]
        for col in ("q", "precip", "swe", "liquid", "soil"):
            delta = x[col] - land["map"][col]
            day = delta.abs().idxmax()
            add(
                "differences",
                model=key,
                field=col,
                date=day.date(),
                control=land["map"].at[day, col],
                value=x.at[day, col],
                delta=delta.at[day],
                total=delta.sum(),
            )
    prior = pd.read_csv(HERE.parent / "cedar/daily.csv")
    np.testing.assert_allclose(prior.Map, q["map"], rtol=1e-10)
    pooled(q, land, add)
    # Keep the previous screens and masks exactly. The original reducer uses
    # its final entry as the treatment when computing bootstrap contrasts.
    complete = list(land)
    for k in complete[1:]:
        tables = {}

        def collect(table, tables=tables, **row):
            tables.setdefault(table, []).append(row)

        pair = {"map": land["map"], "Rule": land[k]}
        shared = q[["obs", "estimated", "map", k]].rename(columns={k: "Rule"})
        ev.summaries("cedar", shared, pair, MM, collect)
        ev.events("cedar", shared, pair, None, collect)
        ev.screens(tables, list(pair), collect)
        for table, rows in tables.items():
            for row in rows:
                if row.get("model") == "Rule" or "model" not in row:
                    row["model"] = k
                elif k != complete[1]:
                    continue
                add(table, **row)
    summary = summarize(data, land, q)
    data["summary"] = summary
    data["effects"] = effects(summary.set_index("model").drop(columns=PAIRS))
    data["verification"] = pd.concat(
        [pd.read_csv(root / f"{s}-checks.csv") for s in SOILS]
    )
    data["daily"] = daily.reset_index(names="date")
    for name, rows in data.items():
        ev.write(out / f"{name}.csv", rows)
    print(
        summary[
            ["model", "nse", "kge", "joint", "bias_pct", "q1994", "q1999"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    score(
        Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "results"
    )
