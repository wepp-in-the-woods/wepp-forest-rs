"""Read all states and compare each station against identical observation dates."""

import json, sys, re
from pathlib import Path
import numpy as np
import pandas as pd
from run import SITES, DATES, HERE

sys.path[:0] = [str(HERE.parent / x) for x in ["balance", "snow"]]
from extract import snow_fields
from compare import observations

EVAL = DATES[(DATES >= "1982-10-01") & (DATES <= "2025-09-30")]
WY = EVAL.year + (EVAL.month >= 10)
YEARS = np.unique(WY)
KEYS = ["rst-daily", "rst-embedded", "hp-daily", "hp-embedded"]


def load(path, ledger, source):
    t = pd.read_parquet(path / "interchange/H.wat.parquet")
    assert len(t) == len(DATES) and (t.OFE == 1).all()
    assert (t.year == DATES.year).all() and (t.julian == DATES.day_of_year).all()
    s = t["Snow-Water"].to_numpy()
    depth, density = snow_fields((path / "H195.hbp").read_bytes(), 1).T
    diff = abs(s - depth * density)
    u = np.finfo("f4").eps.item() / 2
    assert (diff <= (1 / (1 - u) ** 3 - 1) * s + 0.5e-9 * density).all()
    residual = t.P - t.RM - np.diff(s, prepend=0.0)
    log = path.with_suffix(".log").read_text()
    checks = re.findall(r"max_signed_m3=(\S+) bound_m3=(\S+)", log)
    assert len(checks) == (5 if path.name.startswith("D") else 0)
    assert all(abs(float(x)) <= float(y) for x, y in checks)
    i = residual.abs().idxmax()
    ledger.append(
        dict(
            site=path.parent.name,
            case=path.name,
            checks=len(checks),
            sum_source_mm=source.sum(),
            sum_received_mm=t.P.sum(),
            sum_liquid_mm=t.RM.sum(),
            terminal_swe_mm=s[-1],
            balance_mm=residual.sum(),
            max_abs_mm=abs(residual.iloc[i]),
            date=str(DATES[i].date()),
            max_depth_density_diff_mm=max(diff),
        )
    )
    return pd.DataFrame(
        dict(s=s, d=depth, p=t.P.to_numpy(), r=t.RM.to_numpy()), index=DATES
    ).loc[EVAL]


def annual(s):
    i = s.argmax()

    def first(level):
        a = np.flatnonzero(s[i:] <= level)
        return int(i + a[0]) if len(a) and s[i] > 0 else None

    return dict(peak=float(s[i]), when=int(i), half=first(s[i] / 2), out=first(0.0))


def scores(x, y):
    y, x = np.array(y), np.array(x)
    r = np.corrcoef(x, y)[0, 1]
    alpha = x.std() / y.std()
    beta = x.mean() / y.mean()
    return dict(
        nse=1 - np.sum((x - y) ** 2) / np.sum((y - y.mean()) ** 2),
        kge=1 - np.linalg.norm([r - 1, alpha - 1, beta - 1]),
        mae=abs(x - y).mean(),
        bias=(x - y).mean(),
    )


def measure(work):
    ledger = []
    agg = []
    yearly = []
    ver = []
    payload = {}
    alternate = []
    for site, loc in SITES.iterrows():
        folder = work / str(site)
        obs = (
            observations(site)
            .loc[EVAL]
            .rename(columns=dict(obs_swe="s", obs_depth="d"))
        )
        assert obs.s.notna().all() and obs.s.ge(0).all()
        src = pd.read_parquet(folder / "daily.cli.parquet")
        assert (src.precip_mm[src.precip_mm > 0] > 0.1).all()
        source = src.precip_mm.to_numpy()
        sim = {
            key: load(folder / key, ledger, source)
            for mode in "DS"
            for k in KEYS
            for key in [mode + "-" + k]
        }
        for k in KEYS:
            z = sim["D-" + k].s - sim["S-" + k].s
            i = z.abs().idxmax()
            ver.append(
                dict(
                    site=site,
                    case=k,
                    max_abs_mm=z.abs().max(),
                    date=i.date(),
                    distributed_mm=sim["D-" + k].s[i],
                    standard_mm=sim["S-" + k].s[i],
                    mean_abs_mm=z.abs().mean(),
                )
            )
        if site == 724:
            for k, t in sim.items():
                test = load(work / "724-swap" / k, ledger, source)
                diff = test.s - t.s
                i = diff.abs().idxmax()
                alternate.append(
                    dict(
                        case=k,
                        mean_abs_mm=abs(diff).mean(),
                        max_abs_mm=abs(diff).max(),
                        date=i.date(),
                        midpoint_mm=t.s[i],
                        swap_mm=test.s[i],
                        nse_delta=scores(test.s, obs.s)["nse"]
                        - scores(t.s, obs.s)["nse"],
                    )
                )
        item = dict(name=loc["name"], metres=round(loc.elevation * 0.3048), years={})
        payload[str(site)] = item
        for yr in YEARS:
            sel = WY == yr
            o = obs[sel]
            a = annual(o.s.to_numpy())

            def series(x, scale):
                return [int(round(v * scale)) if np.isfinite(v) else None for v in x]

            rec = dict(
                obs=dict(**a, s=series(o.s, 100), d=series(o.d, 1000)),
                flags=o.WTEQ.tolist(),
                fix=np.flatnonzero(
                    ~src.source_observed.to_numpy()[DATES.get_indexer(o.index)]
                ).tolist(),
            )
            item["years"][str(yr)] = rec
            for k, t in sim.items():
                x = t[sel]
                b = annual(x.s.to_numpy())
                p = a["when"]
                delta = x.s - o.s
                row = dict(
                    site=site,
                    year=yr,
                    mode=k[0],
                    case=k[2:],
                    obs_peak_mm=a["peak"],
                    peak_mm=b["peak"],
                    obs_peak_date=o.index[p].date(),
                    peak_date=o.index[b["when"]].date(),
                    peak_bias_mm=b["peak"] - a["peak"],
                    peak_lag_d=b["when"] - p,
                    half_lag_d=b["half"] - a["half"]
                    if None not in [a["half"], b["half"]]
                    else np.nan,
                    out_lag_d=b["out"] - a["out"]
                    if None not in [a["out"], b["out"]]
                    else np.nan,
                    at_obs_peak_bias_mm=delta.iloc[p],
                    rise_mae_mm=delta.iloc[: p + 1].abs().mean(),
                    fall_mae_mm=delta.iloc[p + 1 :].abs().mean(),
                    apr1_bias_mm=delta.loc[f"{yr}-04-01"],
                    mae_mm=delta.abs().mean(),
                )
                yearly.append(row)
                if k[0] == "D":
                    rec[k[2:]] = dict(
                        **b,
                        s=series(x.s, 100),
                        d=series(x.d, 1000),
                        p=series(x.p, 100),
                        r=series(x.r, 100),
                        rise=row["rise_mae_mm"],
                        fall=row["fall_mae_mm"],
                        mae=row["mae_mm"],
                    )
        years = pd.DataFrame(yearly)
        for k, t in sim.items():
            a = years[
                (years.site == site) & (years["mode"] == k[0]) & (years.case == k[2:])
            ]
            assert len(a) == 43
            v = obs.WTEQ.str.startswith("V/")
            row = dict(
                site=site,
                mode=k[0],
                case=k[2:],
                **scores(t.s, obs.s),
                v_days=v.sum(),
                v_mae_mm=(t.s[v] - obs.s[v]).abs().mean(),
                depth_days=obs.d.count(),
                depth_mae_m=(t.d - obs.d).abs().mean(),
                peak_bias_mm=a.peak_bias_mm.mean(),
                peak_mae_mm=a.peak_bias_mm.abs().mean(),
                peak_lag_d=a.peak_lag_d.mean(),
                peak_abs_d=a.peak_lag_d.abs().mean(),
                half_lag_d=a.half_lag_d.mean(),
                out_lag_d=a.out_lag_d.mean(),
                out_abs_d=a.out_lag_d.abs().mean(),
                out_n=a.out_lag_d.count(),
                apr1_bias_mm=a.apr1_bias_mm.mean(),
                rise_mae_mm=a.rise_mae_mm.mean(),
                fall_mae_mm=a.fall_mae_mm.mean(),
                obs_peak_mm=a.obs_peak_mm.mean(),
                peak_mm=a.peak_mm.mean(),
            )
            agg.append(row)
    for file, records in [
        ("balances", ledger),
        ("scores", agg),
        ("years", yearly),
        ("paired", ver),
        ("rubicon", alternate),
    ]:
        pd.DataFrame(records).to_csv(
            HERE / f"{file}.csv", index=False, float_format="%.10g"
        )
    (work / "series.json").write_text(
        json.dumps(payload, separators=(",", ":"), allow_nan=False)
    )


if __name__ == "__main__":
    measure(Path(sys.argv[1]))
