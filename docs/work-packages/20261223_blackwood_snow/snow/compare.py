"""S13 paired snow diagnostics. Consume S12 extracts, never run a model."""

import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from baseline import DATA, S12, WINDOWS

S8 = S12.parent / "20261222_s8_blackwood/calibration"
DATES = pd.date_range("1982-01-01", "2025-12-31", name="date")
DAY = pd.Timedelta(days=1)
PAIRS = [
    (848, 195),
    (848, 149),
    (809, 195),
    (809, 149),
    (724, 417),
    (784, 210),
    (428, 195),
]
EVENTS = (
    WINDOWS
    + [("1996-12-29", "1996-12-31"), ("2018-04-06", "2018-04-08")]
    + [
        (t, str((pd.Timestamp(t) + DAY).date()))
        for t in ["1997-01-01", "2005-12-31", "2017-01-08", "2018-04-07", "2021-10-24"]
    ]
)
TICK = 2.54  # one recorded 0.1 inch increment, mm
FLUX = ["obs_p", "D_p", "obs_change", "D_change", "D_rm", "S_p", "S_change", "S_rm"]
FLAGS = ["p_down", "gain_gt_p", "strict"]
CODES = ["PREC", "WTEQ", "SNWD", "TMIN", "TMAX"]


def series(path):
    with gzip.open(path) as stream:
        (station,) = json.load(stream)
    fields = {}
    for element in station["data"]:
        x = pd.DataFrame(element["values"]).set_index("date")
        x.index = pd.to_datetime(x.index)
        fields[element["stationElement"]["elementCode"]] = x
    return pd.concat(fields, axis=1, sort=True)


def observations(site):
    raw = series(
        HERE / "428.json.gz" if site == 428 else DATA / f"observations/{site}.json.gz"
    )
    raw = raw.reindex(pd.date_range(DATES[0], DATES[-1] + DAY))
    # Difference in integer gauge counts so one tick doesn't acquire a false sign.
    ticks = raw[["PREC", "WTEQ"]].xs("value", axis=1, level=1) * 10
    assert (ticks == ticks.round()).fillna(False).where(ticks.notna(), True).all().all()
    p = ticks.PREC.diff()
    reset = (p.index.month == 10) & (p.index.day == 1)
    p.loc[reset] = ticks.PREC[reset]
    swe = ticks.WTEQ
    if site == 428:
        ref = pd.read_csv(
            DATA.parent / "snotel_observed/observations/sites/snotel_css_lab_ca.csv",
            index_col="date",
            parse_dates=True,
        )
        for name, vals in [("precip", ticks.PREC), ("swe", swe)]:
            known = ref[f"observed_{name}_mm"].dropna()
            np.testing.assert_allclose(vals.loc[known.index] * TICK, known, rtol=1e-14)
    x = pd.DataFrame(
        {
            "obs_p": p * TICK,
            "obs_open": swe.shift() * TICK,
            "obs_swe": swe * TICK,
            "obs_change": swe.diff() * TICK,
            "obs_depth": raw.SNWD.value * 0.0254,
            "obs_low": (raw.TMIN.value - 32) / 1.8,
            "obs_high": (raw.TMAX.value - 32) / 1.8,
        }
    )
    x["obs_density"] = x.obs_swe.where(swe > 0) / x.obs_depth.where(x.obs_depth > 0)
    for k in CODES:
        x[k] = raw[k].qcFlag.fillna("-") + "/" + raw[k].qaFlag.fillna("-")
        if k in ("PREC", "WTEQ"):
            x["prev_" + k] = x[k].shift()
    valid = raw.PREC.qcFlag.eq("V") & raw.WTEQ.qcFlag.eq("V")
    x["strict"] = valid & valid.shift(fill_value=False)
    x["p_down"] = p < 0
    x["gain_gt_p"] = swe.diff() > p
    return x


def model(root, hill):
    cli = pd.read_csv(
        DATA / f"runs/p{hill}.cli",
        sep=r"\s+",
        skiprows=15,
        names=[
            "day",
            "month",
            "year",
            "source",
            "dur",
            "tp",
            "ip",
            "high",
            "low",
            "rad",
            "wind",
            "direction",
            "dew",
        ],
    )
    cli.index = pd.to_datetime(cli[["day", "month", "year"]])
    assert cli.index.equals(pd.date_range("1980-01-01", DATES[-1]))
    x = cli[["source", "low", "high"]]
    for mode in "DS":
        z = pd.read_csv(root / f"{mode}{hill}.csv", index_col="date", parse_dates=True)
        assert z.index.equals(cli.index) and z.omitted.eq(0).all()
        z["open"] = z.swe.shift()
        z["change"] = z.swe.diff()
        x = x.join(z.add_prefix(mode + "_"))
    for k in ["p", "open", "swe", "rm"]:
        assert (x["D_" + k].gt(0) == x["S_" + k].gt(0)).all()
    return x.loc[DATES].rename_axis("date")


def masks():
    # S12 centers, independently ranked for ND and the expanded November–March.
    q = pd.read_csv(S12 / "calibrated/daily.csv", index_col="date", parse_dates=True)
    ref = pd.read_csv(S12 / "drainage/flows.csv", index_col="date", parse_dates=True)
    for label, keep in [
        ("ND", DATES.month >= 11),
        ("NM", (DATES.month >= 11) | (DATES.month <= 3)),
    ]:
        pool = DATES[keep]
        masks = pd.DataFrame(index=pool)
        ranked = {}
        for k in ["obs", "F", "S", "D"]:
            centers = []
            for t in (
                q.loc[pool, k]
                .loc[DATES[3] : DATES[-4]]
                .sort_values(ascending=False, kind="stable")
                .index
            ):
                if all(abs(t - d) >= 7 * DAY for d in centers):
                    centers.append(t)
                    if len(centers) == 50:
                        break
            ranked[k] = centers
        for n in [20, 50]:
            bands = {
                k: pool.isin([t + i * DAY for t in centers[:n] for i in range(-3, 4)])
                for k, centers in ranked.items()
            }
            masks[f"obs{n}"] = bands["obs"]
            masks[f"any{n}"] = np.logical_or.reduce(list(bands.values()))
        if label == "ND":
            assert masks.equals(ref[masks.columns])
        yield label, masks


def classify(x):
    wet = (x.obs_p > 0) & (x.D_p > 0)
    dry = (x.obs_p == 0) & (x.D_p == 0)
    pack = (x.obs_open > 0) & (x.D_open > 0)
    x["kind"] = np.select(
        [wet & (x.obs_open == 0) & (x.D_open == 0), wet & pack, dry & pack],
        ["bare", "pack", "dry"],
        default="other",
    )
    # Include a day only if a closing pillow value is available as well.
    x.loc[x.obs_change.isna(), "kind"] = "other"
    known = x.obs_low.le(x.obs_high)
    x["temp"] = np.select(
        [~known, x.obs_low > 0, x.obs_high < 0],
        ["unknown", "warm", "cold"],
        default="mixed",
    )
    x["buffer"] = dry & dry.shift(fill_value=False) & dry.shift(-1, fill_value=False)
    x["matched"] = x.D_p.sub(x.obs_p).abs() <= TICK
    x["wy"] = x.index.year + (x.index.month >= 10)
    return x


def season(x):
    stats = {}
    for k in ["p", "swe", "low", "high", "depth", "density"]:
        v = x[["obs_" + k, ("D_" if k not in ("low", "high") else "") + k]].dropna()
        a, b = v.iloc[:, 0], v.iloc[:, 1]
        stats.update(
            {
                k + "_n": len(v),
                k + "_obs": a.mean(),
                k + "_hill": b.mean(),
                k + "_mae": (b - a).abs().mean(),
            }
        )
    stats.update({c: x[c].sum() for c in FLAGS})
    stats["n"] = len(x)
    stats["nonphysical_density"] = (x.obs_density > 1000).sum()
    return stats


def disappearance(s):
    # First zero after the final positive stock. No inference beyond Sep 30.
    last = s[s > 0].last_valid_index()
    if last is not None and last < s.index[-1]:
        return last + DAY
    return pd.NaT


def annual(x, modes=("obs", "D", "S")):
    for y, w in x.groupby("wy"):
        if not (
            w.index[0] == pd.Timestamp(y - 1, 10, 1)
            and w.index[-1] == pd.Timestamp(y, 9, 30)
        ):
            continue
        if w[["obs_open", "obs_swe", "obs_p"]].isna().any().any():
            continue
        t = w.obs_swe.idxmax()
        pre = w.loc[:t]
        spring = w.loc[f"{y}-04" : f"{y}-07"]
        winter = w.loc[f"{y - 1}-11" : f"{y}-03"]
        dry = winter[winter.kind == "dry"]
        row = {
            "wy": y,
            "oct1": w.obs_p.iloc[0],
            "strict": w.strict.sum(),
            "p_down": w.p_down.sum(),
            "gain_gt_p": w.gain_gt_p.sum(),
            "dry_days": len(dry),
            "peak_flag": w.WTEQ[t],
            "mar_flag": w.WTEQ[pd.Timestamp(y, 3, 31)],
            "pre_p_down": pre.p_down.sum(),
            "pre_nonV": (~pre.strict).sum(),
            "pre_gain_gt_p": pre.gain_gt_p.sum(),
        }
        for k in modes:
            stock = w[k + "_swe"]
            opening = w[k + "_open"].iloc[0]
            p = pre[k + "_p"].sum()
            spr_p = spring[k + "_p"].sum()
            values = {
                "open": opening,
                "peak": stock.max(),
                "peak_date": stock.idxmax(),
                "pre_p": p,
                "margin": opening + p - w.obs_swe.max(),
                "on_peak": stock[t],
                "mar": stock[pd.Timestamp(y, 3, 31)],
                "gone": disappearance(stock),
                "dry_change": dry[k + "_change"].sum(),
                "spring_p": spr_p,
                "spring_change": spring[k + "_change"].sum(),
            }
            if k != "obs":
                values.update(
                    spring_rm=spring[k + "_rm"].sum(), pre_rm=pre[k + "_rm"].sum()
                )
            row.update({k + "_" + name: v for name, v in values.items()})
        row["D_below_peak_at_S_date"] = (
            row["D_peak"] - w.at[row["S_peak_date"], "D_swe"]
        )
        row["S_below_peak_at_D_date"] = (
            row["S_peak"] - w.at[row["D_peak_date"], "S_swe"]
        )
        yield row


def partition(x):
    # All dates with complete stock and precipitation, including mismatched states.
    v = x.dropna(subset=FLUX)
    groups = np.select(
        [
            v.p_down,
            v.kind != "other",
            (v.obs_p > 0) != (v.D_p > 0),
            (v.obs_open > 0) != (v.D_open > 0),
        ],
        ["decrease", v.kind.to_numpy(dtype=str), "wet_disagree", "pack_disagree"],
        default="both_bare_dry",
    )
    for kind, z in v.groupby(groups):
        yield dict(kind=kind, days=len(z), **z[FLUX + FLAGS].sum().to_dict())


def classes(x, masks, lag, flux=FLUX):
    # Selection sensitivity. Keep counts and both signs, including suspect records.
    v = x.loc[masks.index]
    v = v[v.kind != "other"]
    subsets = {
        "all": v,
        "V": v[v.strict],
        "consistent": v[~v.gain_gt_p & ~v.p_down],
        "nearP": v[v.matched],
        "dryInterior": v[v.buffer],
    }
    if lag == 0:
        subsets.update(
            nearPconsistent=v[v.matched & ~v.gain_gt_p],
            sameStock=v[(v.D_open - v.obs_open).abs() <= TICK],
            interiorV=v[v.buffer & v.strict & ~v.gain_gt_p],
            varyingT=v[v.obs_high > v.obs_low],
            warmV=v[(v.temp == "warm") & v.strict],
            bothWarm=v[(v.temp == "warm") & (v.low > 0)],
        )
    for k in masks:
        inside = masks.loc[v.index, k]
        subsets["in_" + k] = v[inside]
        subsets["out_" + k] = v[~inside]
    subsets["V_out_obs20"] = subsets["out_obs20"].loc[lambda z: z.strict]
    for key, sub in subsets.items():
        for kind, z in sub.groupby("kind"):
            yield dict(
                lag=lag,
                sample=key,
                kind=kind,
                days=len(z),
                years=z.wy.nunique(),
                **z[flux + FLAGS].sum().to_dict(),
            )
    for (kind, temp), z in v.groupby(["kind", "temp"]):
        yield dict(
            lag=lag,
            sample=temp,
            kind=kind,
            days=len(z),
            years=z.wy.nunique(),
            **z[flux + FLAGS].sum().to_dict(),
        )


def spells(x, flux=FLUX):
    # Adjacent calendar days in the same class, irrespective of annual mask.
    w = x.copy()
    w.loc[(x.index.month > 3) & (x.index.month < 11), "kind"] = "other"
    group = w.kind.ne(w.kind.shift()).cumsum()
    v = w[w.kind != "other"].copy()
    v["start"] = v.index
    v["end"] = v.index
    v["unknown"] = v.temp == "unknown"
    result = v.groupby(group).agg(
        dict(
            kind="first",
            start="first",
            end="last",
            wy="first",
            obs_open="first",
            D_open="first",
            obs_low="min",
            obs_high="max",
            unknown="sum",
            low="min",
            high="max",
            **{c: "sum" for c in flux + FLAGS},
        )
    )
    result["temp"] = np.select(
        [result.unknown > 0, result.obs_low > 0, result.obs_high < 0],
        ["unknown", "warm", "cold"],
        default="mixed",
    )
    result["days"] = (result.end - result.start).dt.days + 1
    return result.reset_index(drop=True)


def events(x, modes=("obs", "D", "S"), flux=FLUX):
    for start, end in EVENTS:
        w = x.loc[start:end]
        row = dict(
            start=start,
            end=end,
            **w[flux].sum(skipna=False).to_dict(),
            strict=w.strict.sum(),
            gain_gt_p=w.gain_gt_p.sum(),
            p_down=w.p_down.sum(),
            obs_low=w.obs_low.min(skipna=False),
            obs_high=w.obs_high.max(skipna=False),
            low=w.low.min(),
            high=w.high.max(),
        )
        for k in modes:
            row[k + "_open"] = w[k + "_open"].iloc[0]
            for col in ["depth", "density", "swe"]:
                if k + "_" + col in w:
                    row[k + "_" + col] = w[k + "_" + col].iloc[-1]
        yield row


def main(root, out):
    out.mkdir(parents=True, exist_ok=True)
    tab = {}
    bands = dict(masks())
    dates = sorted({t for a, b in EVENTS for t in pd.date_range(a, b)})
    for site, hill in PAIRS:
        obs = observations(site)
        m = model(root, hill)

        def save(name, rows, site=site, hill=hill):
            z = pd.DataFrame(rows)
            tab.setdefault(name, []).append(z.assign(site=site, hill=hill))

        for lag in [0, -1, 1]:
            aligned = obs.set_axis(obs.index - lag * DAY)
            x = classify(m.join(aligned))
            x[FLAGS] = x[FLAGS].astype("boolean").fillna(False).astype(bool)
            for label, mask in bands.items():
                save(
                    "samples", [dict(period=label, **r) for r in classes(x, mask, lag)]
                )
            save("events", [dict(lag=lag, **r) for r in events(x)])
            save("years", [dict(lag=lag, **r) for r in annual(x)])
            winter = x.loc[bands["NM"].index]
            save("climate", [dict(lag=lag, **season(winter))])
            if lag:
                continue
            for label, mask in bands.items():
                save(
                    "partition",
                    [dict(period=label, **r) for r in partition(x.loc[mask.index])],
                )
            save("days", x.loc[dates].reset_index())
            save(
                "by_year",
                [
                    dict(wy=y, kind=k, days=len(z), **z[FLUX + FLAGS].sum().to_dict())
                    for (y, k), z in winter[winter.kind != "other"].groupby(
                        ["wy", "kind"]
                    )
                ],
            )
            intervals = spells(x)
            save("intervals", intervals)
            save(
                "spell_summary",
                [
                    dict(
                        kind=k,
                        temp=t,
                        spells=len(z),
                        **z[["days"] + FLUX + FLAGS].sum().to_dict(),
                    )
                    for (k, t), z in intervals.groupby(["kind", "temp"])
                ],
            )
            save("daily", x.join(bands["NM"]).reset_index())
            rows = []
            for k, z in winter[winter.kind != "other"].groupby("kind"):
                gap = (z.D_change - z.obs_change).abs()
                near = (
                    (gap > TICK) & z.matched & ~z.gain_gt_p & z.obs_high.gt(z.obs_low)
                )
                for pick, date in [
                    ("first_difference", gap[gap > 0].index[0]),
                    ("largest", gap.idxmax()),
                    ("first_near", z[near].first_valid_index()),
                ]:
                    if date is None:
                        continue
                    rows.append(dict(pick=pick, date=date, **z.loc[date].to_dict()))
            save("contrasts", rows)

    # Check the original S12 ND mask and the opening selections independently.
    ref = pd.concat(tab["samples"]).query(
        'site==848 and hill==195 and lag==0 and period=="ND" and sample=="out_obs20"'
    )
    assert ref.set_index("kind").days.loc[["bare", "dry"]].tolist() == [104, 682]
    for key, tables in tab.items():
        z = pd.concat(tables, ignore_index=True)
        z = z[["site", "hill"] + [k for k in z if k not in ("site", "hill")]]
        z.to_csv(out / (key + ".csv"), index=False, float_format="%.10g")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extract", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.extract, args.out)
