"""Reduce full GW1 histories on identical calendars. Discharge in m3/s, loads in tonnes."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from check import SHARES, table
from prepare import D7, HERE, SED, WP


def read(path):
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


def flow(g, obs, estimated, ref):
    s = g.gauge_m3 / 86400
    q = g.volume_m3 / 86400
    r = obs.reindex(g.index)
    sel = r.notna()
    diff = s - ref.gauge_m3.loc[g.index] / 86400
    largest = diff.abs().idxmax()
    out = {
        "days": len(g),
        "obs_days": int(sel.sum()),
        "estimated_days": estimated.reindex(g.index)[sel].sum(),
        "obs_mean": r.mean(),
        "model_mean": s[sel].mean(),
        "route_mean": q[sel].mean(),
        "daily_bias": (s - r).mean(),
        "mae": (s - r).abs().mean(),
        "rmse": ((s - r) ** 2).mean() ** 0.5,
        "nse": 1 - ((s - r) ** 2).sum() / ((r - r.mean()) ** 2).sum(),
        "obs_high": r.max(),
        "obs_date": r.idxmax().date(),
        "daily_high": s[sel].max(),
        "daily_date": s[sel].idxmax().date(),
        "max_delta": diff[largest],
        "delta_date": largest.date(),
        "route_peak": g.peak_m3_s.max(),
        "gauge_peak": g.gauge_peak_m3_s.max(),
        "peak_date": g.gauge_peak_m3_s.idxmax().date(),
    }
    if g.index.to_series().diff().dropna().eq(pd.Timedelta(days=1)).all():
        for name, x in [("obs", r), ("gauge", s.where(sel)), ("route", q.where(sel))]:
            m = x.rolling(7).mean()
            out[name + "_low7"] = m.min()
            out[name + "_low7_end"] = m.idxmin().date()
    return out


def budget(g):
    out = {
        c: g[c].sum() / 1e6
        for c in [
            "base_m3",
            "gain_m3",
            "local_m3",
            "volume_m3",
            "gauge_m3",
            "loss_m3",
            "unmet_m3",
            "change_m3",
        ]
    }
    out = {k[:-3] + "_Mm3": v for k, v in out.items()}
    for c in [
        "hills",
        "detached",
        "released",
        "deposited",
        "bed_change",
        "susp_change",
        "outlet",
    ]:
        out[c + "_t"] = g[c + "_kg"].sum() / 1000
    out.update(
        last_stock_m3=g.stock_m3.iloc[-1],
        last_bed_t=g.bed_kg.iloc[-1] / 1000,
        last_susp_t=g.closing_suspended_kg.iloc[-1] / 1000,
    )
    return out


def reach(case):
    f = pd.read_parquet(table(case, "sediment.channel.daily"))
    net = f.bed_deposition_kg - f.bed_remobilization_kg
    out = {}
    for label, i in [("min", net.idxmin()), ("max", net.idxmax())]:
        row = f.loc[i]
        out.update(
            {
                label + "_change_kg": net[i],
                label + "_reach": int(row.wepp_id),
                label + "_date": pd.to_datetime(
                    f"{int(row.year):04d}{int(row.julian):03d}", format="%Y%j"
                ).date(),
            }
        )
    return out


def events(g, key, m, ids, load, peaks):
    rows = []
    for num, block in g.loc[ids.index].groupby(ids):
        if num == 0:
            continue
        r = peaks.loc[num]
        mass = block.outlet_kg.sum() / 1000
        observed = load.loc[block.index].sum() / 1000
        assert np.isclose(observed, r.observed_t)
        if m == "local":
            np.testing.assert_allclose(
                [mass, block.peak_m3_s.max()],
                [r[key + "_t"], r[key + "_peak_m3_s"]],
                rtol=2.0e-10,
            )
        rows.append(
            {
                "case": key,
                "mode": m,
                "event": num,
                "start": r.start,
                "end": r.end,
                "obs_t": observed,
                "F_t": r.F_t,
                "export_t": mass,
                "signed_t": mass - observed,
                "ratio": mass / observed,
                "obs_daily": r.obs_daily_m3_s,
                "obs_peak": r.obs_annual_peak_m3_s,
                "F_peak": r.F_peak_m3_s,
                "F_peak_date": r.F_peak_date,
                "obs_peak_date": r.obs_peak_date,
                "F_daily": r.F_daily_m3_s,
                "route_peak": block.peak_m3_s.max(),
                "gauge_peak": block.gauge_peak_m3_s.max(),
                "peak_date": block.gauge_peak_m3_s.idxmax().date(),
                "gauge_daily": block.gauge_m3.max() / 86400,
                "gain_m3": block.gain_m3.sum(),
                "loss_m3": block.loss_m3.sum(),
                "bed_t": block.bed_change_kg.sum() / 1000,
            }
        )
    df = pd.DataFrame(rows)
    df["rank"] = df.export_t.rank(ascending=False, method="min").astype(int)
    df["obs_rank"] = df.obs_t.rank(ascending=False, method="min").astype(int)
    df["F_rank"] = df.F_t.rank(ascending=False, method="min").astype(int)
    return df


def reduce(x, dest, span, key):
    obs = read(
        D7 / ("d7b/factorial/results/daily.csv" if key == "Map" else "d7a/daily.csv")
    )
    data = read(SED / "calibration/results/daily.csv")
    ids = data.event
    peaks = pd.read_csv(SED / "results/peaks.csv", index_col="event")
    out = []
    annual = []
    windows = []
    changes = []
    cases = {m: x / f"{span}-{key}-{m}" for m in SHARES}
    runs = {
        m: pd.read_parquet(folder / "checked.parquet") for m, folder in cases.items()
    }
    ref = runs["local"]
    if key != "Map":
        last = (
            pd.read_csv(WP / "20261222_s8_blackwood/peaks.csv")
            .set_index("water_year")
            .loc[1983]
        )
        assert str(last.date) == "1983-05-29"
    for m, g in runs.items():
        pieces = {
            "history": g,
            "evaluation": g.loc[
                "1982-01-01" : "2003-09-29" if key == "Map" else "2025-12-31"
            ],
        }
        for label, months in [
            ("winter", [12, 1, 2]),
            ("spring", [3, 4, 5]),
            ("summer", [6, 7, 8]),
            ("autumn", [9, 10, 11]),
        ]:
            block = pieces["evaluation"]
            pieces[label] = block[block.index.month.isin(months)]
        if key != "Map":
            w = events(g, key, m, ids, data.observed, peaks)
            windows.append(w)
            post = (ids == 0) & (ids.rolling(8, min_periods=1).max() > 0)
            for label, mask in [
                ("all_loads", ids >= 0),
                ("storms", ids > 0),
                ("between", ids == 0),
                ("post7", post),
                ("floods", ids.isin([22, 23])),
            ]:
                pieces[label] = g.loc[ids[mask].index]
        for label, f in pieces.items():
            rec = dict(
                case=key,
                mode=m,
                period=label,
                **budget(f),
                **flow(f, obs.obs, obs.estimated, ref),
            )
            if label == "history":
                rec.update(reach(cases[m]))
            if label in ["all_loads", "storms", "between", "post7", "floods"]:
                rec.update(
                    obs_t=data.loc[f.index, "observed"].sum() / 1000,
                    F_t=data.loc[f.index, "F"].sum() / 1000,
                )
            out.append(rec)
        for year, f in g.groupby(g.index.year):
            annual.append(
                dict(
                    case=key,
                    mode=m,
                    year=year,
                    **budget(f),
                    **flow(f, obs.obs, obs.estimated, ref),
                )
            )
    for label, a, b in [
        ("water", "held", "local"),
        ("switch", "zero", "held"),
        ("total", "zero", "local"),
    ]:
        for col in (
            "gauge_m3",
            "loss_m3",
            "stock_m3",
            "gauge_peak_m3_s",
            "detached_kg",
            "outlet_kg",
            "bed_kg",
            "released_kg",
        ):
            diff = runs[a][col] - runs[b][col]
            i = diff.abs().idxmax()
            changes.append(
                {
                    "case": key,
                    "contrast": label,
                    "field": col,
                    "largest_date": i.date(),
                    "largest_signed": diff[i],
                    "left": runs[a][col][i],
                    "right": runs[b][col][i],
                    "end_or_sum": diff.iloc[-1]
                    if col in ["stock_m3", "bed_kg"]
                    else diff.sum()
                    if col != "gauge_peak_m3_s"
                    else None,
                }
            )
    for name, rows in [
        ("periods", out),
        ("annual", annual),
        ("changes", changes),
        ("events", windows),
    ]:
        if rows:
            df = pd.concat(rows) if name == "events" else pd.DataFrame(rows)
            df.to_csv(dest / f"{key}-{name}.csv", index=False, float_format="%.12g")


def merge(x, dest):
    for name in ["periods", "annual", "changes", "events", "checks"]:
        paths = [
            dest / f"{k}-{name}.csv"
            for k in ["D10", "D25", "Rule", "Map"]
            if k != "Map" or name != "events"
        ]
        if name == "checks":
            paths = [
                x / f"{span}-{k}-checks.csv"
                for span in ["pilot", "full"]
                for k in (
                    ["D10", "Rule"]
                    if span == "pilot"
                    else ["D10", "D25", "Rule", "Map"]
                )
            ]
        pd.concat([pd.read_csv(p) for p in paths], ignore_index=True).to_csv(
            dest / f"{name}.csv", index=False, float_format="%.12g"
        )


def dry():
    f = pd.read_csv(HERE / "dry.csv")
    assert len(f) == 90
    h = f.pivot(
        index=["runon_m3", "base_m3"],
        columns="choice",
        values=["loss_m3", "routed_m3", "peak_600s_m3_s"],
    )
    for _, x in h.iterrows():
        for field in h.columns.levels[0]:
            assert x[field, "auto"] == x[field, "on" if x.name[1] > 0 else "off"]


if __name__ == "__main__":
    dry()
    x, dest = map(Path, sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    if len(sys.argv) == 3:
        merge(x, dest)
    else:
        reduce(x, dest, *sys.argv[3:])
