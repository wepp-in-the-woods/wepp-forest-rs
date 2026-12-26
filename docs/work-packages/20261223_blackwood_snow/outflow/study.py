"""Observation-only test for outflow with subfreezing snow at instrumented depths."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sources import HERE, col, davos, smet, table, verify

SITES = {"CDP": col, "WFJ": davos}
STATES = ["cold", "mixed", "near"]
BAND = 0.2  # °C, grouping on the scale of the temperature measurements
MARGIN = 0.10  # m, minimum snow above a sensor for the main comparison


def profile(x, h, t, margin=MARGIN):
    # Exclude the ground and require measured cover over a sensor.
    d = x.depth.to_numpy()[:, None]
    valid = (h > 0.01) & (np.round(d - h, 6) > margin) & np.isfinite(t)
    z = np.where(valid, t, np.nan)
    p = pd.DataFrame(index=x.index)
    p["n"] = valid.sum(axis=1)
    p["low"] = np.fmin.reduce(z, axis=1)
    p["high"] = np.fmax.reduce(z, axis=1)
    p["bottom"] = np.fmin.reduce(np.where(valid, h, np.nan), axis=1)
    p["top"] = np.fmax.reduce(np.where(valid, h, np.nan), axis=1)
    p["span"] = (p.bottom < x.depth / 2) & (p.top >= x.depth / 2)
    return p


def state(p, band=BAND):
    ok = (p.n >= 2) & (p.high <= BAND)
    return pd.Series(
        np.select(
            [~ok, p.high < -band, p.low < -band], ["missing", "cold", "mixed"], "near"
        ),
        index=p.index,
    )


def hours(x, h, t, site):
    factor = 2 if site == "WFJ" else 1
    x = x.join(profile(x, h, t))
    x["state"] = state(x)
    # Stricter check at every original sample in the hour and one hour on
    # either side of its timestamp. No filling across gaps.
    strict = (x.high < -0.5) & (x.n >= 2) & x.span
    x["strict"] = strict.rolling(2 * factor + 1, center=True).sum().eq(2 * factor + 1)
    for offset in [0.1, 0.5, 1.0]:
        x["band" + str(int(offset * 10))] = state(x, offset)
    for margin in [0.02, 0.20]:
        x["cover" + str(int(margin * 100))] = state(profile(x, h, t, margin))
    # Hourly amounts for intervals ending at :00. Temperatures stay instantaneous.
    if factor == 2:
        for name in ["q5", "p"]:
            x[name] = x[name].rolling(2).sum()
        x["sw"] = x.sw.rolling(2).mean()
        x["q"] = x["q5"] = x.q5.round(4)
        x = x[x.index.minute == 0].copy()
    x["season"] = x.index.year + (x.index.month >= 8)
    x["prior24"] = x.p.rolling(24).sum()
    x["weather"] = np.select(
        [x.p.isna(), x.p > 0, x.prior24 == 0, x.prior24.isna()],
        ["unknown", "wet", "dry", "unknown"],
        "recent",
    )
    if site == "CDP":
        x.loc[x.rain > 0, "weather"] = "rain"
        x.loc[(x.rain == 0) & (x.snow > 0), "weather"] = "snow"
    return x


# Descriptive bins only. 0.4 mm spans at least two 0.2 mm increments,
# the coarsest recorded step in the Swiss series. Also retain the full
# range from any nonzero reading through 1 mm/h.
FLOW = 0.4


def strata(a):
    d = a.weather.eq("dry")
    yield "all", a
    for name in a.weather.unique():
        yield name, a[a.weather == name]
    yield "dry_sun", a[d & (a.air > 0) & (a.sw > 0) & (a.skin >= -BAND)]


def count(a):
    q = a.q
    hit = a[q >= FLOW]
    return {
        "hours": len(a),
        "winters": a.season.nunique(),
        "positive": (q > 0).sum(),
        "ge02": (q >= 0.2).sum(),
        "ge04": len(hit),
        "ge1": (q >= 1).sum(),
        "dates": hit.index.normalize().nunique(),
        "hit_winters": hit.season.nunique(),
        "max_mm_h": q.max(),
        "mean5_mm_h": a.q5.mean(),
        "mean1_mm_h": a.q1.mean() if "q1" in a else np.nan,
    }


def report(x, site, tables):
    good = x.q.notna() & x.state.ne("missing")
    a = x[good]
    tables["coverage"].append(
        {
            "site": site,
            "first": x.index.min(),
            "last": x.index.max(),
            "hours": len(x),
            "flow_available": x.q.notna().sum(),
            "buried_pair": (x.n >= 2).sum(),
            "profile_eligible": x.state.ne("missing").sum(),
            "paired": good.sum(),
            "first_pair": a.index.min(),
            "last_pair": a.index.max(),
        }
    )
    for group, s in strata(a):
        for label in STATES:
            tables["profiles"].append(
                dict(
                    site=site, group=group, profile=label, **count(s[s.state == label])
                )
            )
    cold = a[a.state == "cold"]
    for yr, b in a.groupby("season"):
        for label in STATES:
            v = b[b.state == label]
            dry = v[v.weather == "dry"]
            tables["seasons"].append(
                dict(
                    site=site,
                    season=yr,
                    profile=label,
                    **count(v),
                    dry=len(dry),
                    dry_ge04=(dry.q >= FLOW).sum(),
                )
            )

    def sensitivity(key, mask, q=x.q):
        z = x.loc[mask & q.notna()].copy()
        z["q"] = q.reindex(z.index)
        for k, v in [("all", z), ("dry", z[z.weather == "dry"])]:
            r = count(v)
            tables["sensitivity"].append(
                dict(
                    site=site,
                    test=key,
                    group=k,
                    **{c: r[c] for c in r if not c.startswith("mean")},
                )
            )

    for key in ["state", "band1", "band5", "band10", "cover2", "cover20"]:
        sensitivity(key, x[key] == "cold")
    base = x.state == "cold"
    sensitivity("strict", x.strict)
    stable = x.strict & x.cover2.eq("cold") & x.cover20.eq("cold")
    sensitivity("strict_all_covers", stable)
    for offset in [-1, 1]:
        sensitivity(f"temperature_{offset:+d}h", base.shift(-offset, fill_value=False))
    if site == "CDP":
        sensitivity("rate_as_labelled", base, np.minimum(x.q1, x.q5 * 25 / 24))
        sensitivity("1m2_only", base, x.q1)
        sensitivity("5m2_only", base, x.q5)
    else:
        sensitivity("omit_2000", base & (x.season != 2000))
        sensitivity("omit_2000_2011", base & ~x.season.isin([2000, 2011]))
        sensitivity("strict_omit_2000_2011", x.strict & ~x.season.isin([2000, 2011]))
        sensitivity(
            "strict_all_covers_omit_2000_2011", stable & ~x.season.isin([2000, 2011])
        )
    # Calendar clusters and uninterrupted runs are separate. An observation
    # gap or change of thermal group terminates a run.
    hit = base & x.q.ge(FLOW)
    for _, cluster in x.loc[hit].groupby((~hit).cumsum()[hit]):
        tables["runs"].append(
            {
                "site": site,
                "start": cluster.index[0],
                "end": cluster.index[-1],
                "season": cluster.season.iloc[0],
                "hours": len(cluster),
                "strict": cluster.strict.sum(),
                "dry": cluster.weather.eq("dry").sum(),
                "rain": cluster.rain.sum() if site == "CDP" else np.nan,
                "precip": cluster.p.sum(min_count=len(cluster)),
                "q1": cluster.q1.sum() if site == "CDP" else np.nan,
                "q5": cluster.q5.sum(),
                "max_q5": cluster.q5.max(),
                "coldest": cluster.low.min(),
                "warmest": cluster.high.max(),
            }
        )
    for d, row in cold[cold.q >= FLOW].iterrows():
        tables["detections"].append(
            dict(
                site=site,
                time=d,
                **row[
                    [
                        "weather",
                        "depth",
                        "n",
                        "bottom",
                        "top",
                        "low",
                        "high",
                        "skin",
                        "air",
                        "sw",
                        "p",
                        "prior24",
                        "q5",
                        "strict",
                    ]
                ].to_dict(),
                q1=row.get("q1", np.nan),
            )
        )


def balance(x, site, folder, tables):
    # Only consecutive, positive manual SWE observations in one snow season.
    if site == "CDP":
        swe = table(folder / "774237.tab").iloc[:, 5].dropna()
        swe.index += pd.Timedelta(hours=12)
    else:
        swe = smet(folder / "w.smet").SWE_M.dropna()
    for start, end in zip(swe.index, swe.index[1:]):
        if start not in x.index or end not in x.index or min(swe[start], swe[end]) <= 0:
            continue
        if x.at[start, "season"] != x.at[end, "season"]:
            continue
        v = x.loc[start:end].iloc[1:]
        if not ((v.state == "cold") & (v.q >= FLOW)).any():
            continue
        for name in ["q5", "q1"] if site == "CDP" else ["q5"]:
            precip = v.p.sum(min_count=len(v))
            q = v[name].sum(min_count=len(v))
            alt = x.loc[start:end].iloc[:-1]
            tables["balances"].append(
                {
                    "site": site,
                    "collector": name,
                    "first": start,
                    "last": end,
                    "hours": len(v),
                    "hits": ((v.state == "cold") & (v.q >= FLOW)).sum(),
                    "swe0_mm": swe[start],
                    "swe1_mm": swe[end],
                    "p_mm": precip,
                    "delivered_mm": q,
                    "residual_mm": swe[start] + precip - q - swe[end],
                    "alternate_clock_mm": swe[start]
                    + alt.p.sum(min_count=len(alt))
                    - alt[name].sum(min_count=len(alt))
                    - swe[end],
                }
            )


def main(root):
    verify(root)
    tables = {
        k: []
        for k in (
            "coverage",
            "profiles",
            "sensitivity",
            "seasons",
            "detections",
            "runs",
            "balances",
        )
    }
    for site, reader in SITES.items():
        x = hours(*reader(root), site)
        report(x, site, tables)
        balance(x, site, root, tables)
        x.to_parquet(root / f"{site}.parquet")
    for name, records in tables.items():
        pd.DataFrame(records).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
