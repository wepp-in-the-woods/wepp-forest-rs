"""Compare paired full-history runs. Never choose a setting from a seasonal subset."""

import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from cases import completed, N5, HERE, ARCHIVE, case_path

sys.path.insert(0, str(N5))
import score as ref

PKG = N5.parents[1]
S13 = PKG / "20261223_blackwood_snow"
DAILY = PKG / "20261222_s8_blackwood/daily.csv"
F25 = Path("/workdir/blackwood-three-TOsLHmyQ/260430/daily.csv")
AREA = 26_579_114.487
MM = 86400 * 1000 / AREA
NAMES = dict(base="D10", previous="P10", standard="S10")
CAL = pd.date_range("1980-01-01", "2025-12-31", name="date")
SEASONS = {
    "annual": list(range(1, 13)),
    "Nov–Mar": [11, 12, 1, 2, 3],
    "Apr–Jul": [4, 5, 6, 7],
    "Aug–Oct": [8, 9, 10],
    "Jul–Sep": [7, 8, 9],
}


def save(name, rows, folder=HERE):
    df = pd.DataFrame(rows)
    df.to_csv(folder / (name + ".csv"), float_format="%.10g", index=False)
    return df


def archive():
    assert (
        hashlib.sha256(DAILY.read_bytes()).hexdigest()
        == "8d6936319320b943f220d35b799a4e70945d1dd38ead04746980c368fb4959d9"
    )
    assert (
        hashlib.sha256(F25.read_bytes()).hexdigest()
        == "229058a7d9748d276edd23296bb29e292abbc6085b0ba8eb7a5ebb8b9b3719e3"
    )
    gauge = pd.read_csv(DAILY, index_col="date", parse_dates=True)
    native = pd.read_csv(F25, index_col="date", parse_dates=True)
    flags = pd.read_csv(
        PKG / "20261223_blackwood_diagnosis/lateral/availability/peak-flags-F25.csv",
        parse_dates=["date"],
    )
    assert gauge.index.equals(CAL) and native.index.equals(CAL)
    q = pd.DataFrame(
        dict(
            obs=gauge.mean_m3_s,
            estimated=gauge.flow_flags.str.contains("ESTIMATED", na=False),
            native_flag=CAL.isin(flags.date),
            F=native.volume_m3 / 86400,
            N5=pd.read_parquet(ARCHIVE / "all.parquet").q,
        ),
        index=CAL,
    )
    prev = pd.read_csv(N5 / "blackwood.csv", index_col="date", parse_dates=True)
    assert q.estimated.sum() == 2021 and len(flags) == 8
    np.testing.assert_allclose(
        q.loc["1982":, ["obs", "F", "N5"]], prev[["obs", "F", "D-both"]], rtol=1e-8
    )
    assert (q.loc["1982":, "estimated"] == prev.estimated).all()
    return q


def skill(a, b):
    r = np.corrcoef(a, b)[0, 1]
    alpha = np.std(a) / np.std(b)
    beta = np.mean(a) / np.mean(b)
    nse = 1 - ((a - b) ** 2).mean() / np.var(b)
    kge = 1 - np.linalg.norm([r - 1, alpha - 1, beta - 1])
    return dict(
        joint=(nse + kge) / 2,
        nse=nse,
        kge=kge,
        r=r,
        alpha=alpha,
        beta=beta,
        bias_pct=100 * (beta - 1),
        rmse=np.sqrt(np.mean((a - b) ** 2)),
    )


def periods(q):
    yield "1980–2025", q
    yield "1981–2025", q.loc["1981":]
    yield "1982–2025", q.loc["1982":]
    yield "Unestimated", q[~q.estimated]
    yield "Clean", q[(~q.estimated) & (~q.native_flag)]
    for m in ref.masks.query("basin=='blackwood' and selection!='all'").itertuples():
        x = q.loc["1982":]
        x = (
            x[~x.estimated]
            if m.selection == "measured"
            else x[~x.estimated & ~x.native_flag]
        )
        assert x.index.equals(ref.dates(m))
        yield "N5 " + m.selection, x


def statistics(q, models):
    for period, x in periods(q):
        if "Q25" in models and x.Q25.isna().any():
            candidates = [k for k in models if k != "Q25"]
        else:
            candidates = models
        for step, z in [
            ("daily", x),
            ("monthly", x[["obs", *candidates]].resample("MS").mean().dropna()),
        ]:
            for k in candidates:
                yield dict(
                    model=k,
                    period=period,
                    step=step,
                    n=len(z),
                    **skill(z[k], z.obs),
                    volume_error_Mm3=(x[k] - x.obs).sum() * 0.0864,
                )


def compare(q, models):
    stats = save("scores", list(statistics(q, models)))
    a = stats.query("period=='1980–2025' and step=='daily'").set_index("model")
    assert set(a.index) == set(models) - {"Q25"}
    eligible = [tag for tag in ["25", "10", "25L", "10L"] if "P" + tag in a.index]
    assert len(eligible) == 4
    d, p = [
        max(
            [prefix + t for t in eligible],
            key=lambda k: a.at[k, "joint"],
        )
        for prefix in "DP"
    ]
    print("Best full-record D6 and previous", d, p)
    match = [
        ("Standard at 25", "D25", "S25"),
        ("Selected", d, p),
        ("N5", "D25", "N5"),
        ("Previous vs N5", "P25", "N5"),
        ("D6 gain", d, "D25"),
        ("Previous gain", p, "P25"),
    ]
    for tag in eligible:
        match.append((tag, "D" + tag, "P" + tag))
    rows = []
    weights = np.random.default_rng(20261226).multinomial(
        46, np.full(46, 1 / 46), size=10000
    )
    boot = {}
    for k in a.index:
        vals = ref.bootstrap(pd.DataFrame(dict(sim=q[k], obs=q.obs)), weights)
        vals["joint"] = (vals["nse"] + vals["kge"]) / 2
        boot[k] = vals
    for role, left, right in match:
        diff = q[left] - q[right]
        day = diff.abs().idxmax()
        first = diff.ne(0).idxmax() if diff.ne(0).any() else None
        z = dict(
            pair=role,
            left=left,
            right=right,
            first=first.date() if first else None,
            largest=day.date(),
            delta_m3s=diff[day],
            delta_Mm3=diff.sum() * 0.0864,
        )
        for key in ("joint", "nse", "kge", "bias_pct"):
            z[key] = a.at[left, key] - a.at[right, key]
            z[key + "_lo"], z[key + "_hi"] = np.quantile(
                boot[left][key] - boot[right][key], [0.025, 0.975]
            )
        rows.append(z)
    common = q.loc["1981":]
    w = np.random.default_rng(20261226).multinomial(45, np.full(45, 1 / 45), size=10000)
    vals = {}
    for k in ["Q25", "D25"]:
        vals[k] = ref.bootstrap(pd.DataFrame(dict(sim=common[k], obs=common.obs)), w)
        vals[k]["joint"] = (vals[k]["nse"] + vals[k]["kge"]) / 2
    table = stats.query("period=='1981–2025' and step=='daily'").set_index("model")
    diff = common.Q25 - common.D25
    day = diff.abs().idxmax()
    z = dict(
        pair="PRISM",
        left="Q25",
        right="D25",
        first=diff.ne(0).idxmax().date(),
        largest=day.date(),
        delta_m3s=diff[day],
        delta_Mm3=diff.sum() * 0.0864,
    )
    for key in vals["Q25"]:
        z[key] = table.at["Q25", key] - table.at["D25", key]
        z[key + "_lo"], z[key + "_hi"] = np.quantile(
            vals["Q25"][key] - vals["D25"][key], [0.025, 0.975]
        )
    rows.append(z)
    save("headroom", rows)
    return match


def blocks(path, key, x):
    if key == "N5":
        return ref.subdaily(path, x).rename(columns={"sim": key})
    daily = {}
    for line in (path / "route.log").open():
        if line.startswith("OUT "):
            _, y, j, array = line.split(" ", 3)
            d = pd.to_datetime(y + j.zfill(3), format="%Y%j")
            a = np.array(json.loads(array))
            assert len(a) == 145 and d not in daily
            z = ((a[1:] + a[:-1]) / 2).reshape(48, 3).mean(axis=1)
            np.testing.assert_allclose(z.mean(), x.at[d, "q"], rtol=np.finfo("f4").eps)
            daily[d] = z
    assert len(daily) == 10
    b = pd.read_csv(N5 / "blocks.csv", parse_dates=["start"])
    b[key] = [daily[t.normalize()][t.hour * 2 + t.minute // 30] for t in b.start]
    return b


def flood(q, h, models):
    peaks = []
    groups = []
    storms = []
    for key in models:
        tab = ref.peaks(pd.DataFrame(dict(sim=q[key], obs=q.obs)), "blackwood", "full")
        assert len(tab) == 150
        peaks.append(tab.assign(model=key))
        for pool, v in tab.groupby("pool"):
            for n in [20, 50]:
                groups.append(
                    dict(model=key, pool=pool, n=n, **ref.reduction(v[v["rank"] <= n]))
                )
    save("floods", pd.concat(peaks))
    save("pools", groups)
    for event, v in h.groupby("event"):
        assert len(v) == 96
        for k in h.columns[3:]:
            storms.append(
                dict(
                    model=k,
                    event=event,
                    peak=v[k].max(),
                    obs=v.observed.max(),
                    lag_h=(np.argmax(v[k]) - np.argmax(v.observed)) * 0.5,
                    obs_m3=v.observed.sum() * 1800,
                    model_m3=v[k].sum() * 1800,
                    rmse=np.sqrt(((v[k] - v.observed) ** 2).mean()),
                )
            )
    save("storms", storms)
    save("blocks", h)


def seasons(q, models, water, prefix=""):
    dates = q.index
    count = dates.year.nunique()
    years = []
    season = []
    supply = []
    hydro = []
    for k in ["obs"] + models:
        for y, g in q.groupby(q.index.year):
            v = g[k]
            spring = v[v.index.month.isin(SEASONS["Apr–Jul"])]
            centroid, half = ref.timing(spring)
            years.append(
                dict(
                    model=k,
                    year=y,
                    annual=v.sum() * MM,
                    centroid=centroid,
                    half=half,
                    peak=v.max(),
                    summer_p10=v[v.index.month.isin(SEASONS["Aug–Oct"])].quantile(0.10),
                )
            )
        for name, months in SEASONS.items():
            take = dates.month.isin(months)
            z = q.loc[take, k]
            vals = dict(
                model=k,
                period=name,
                runoff=z.sum() * MM / count,
                p10=z.quantile(0.10),
                **skill(z, q.loc[take, "obs"]),
            )
            if k in water:
                x = water[k].loc[take]
                vals.update(
                    {
                        c: x[c].sum() / count
                        for c in [
                            "precip",
                            "snow",
                            "liquid",
                            "et",
                            "surface",
                            "lateral",
                            "deep",
                            "base",
                            "delivery",
                            "exchange",
                        ]
                    }
                )
                vals.update(
                    {c: x[c].mean() for c in ["soil", "swe", "ice", "gw", "reach"]}
                )
                vals["sept"] = water[k].loc[dates.month == 9, "soil"].mean()
            season.append(vals)
        for m in range(1, 13):
            take = dates.month == m
            rec = dict(model=k, month=m, q=q.loc[take, k].mean())
            if k in water:
                z = water[k].loc[take]
                rec.update(
                    {
                        c: z[c].sum() / count
                        for c in [
                            "precip",
                            "snow",
                            "liquid",
                            "et",
                            "surface",
                            "lateral",
                            "deep",
                            "base",
                            "delivery",
                        ]
                    }
                )
                rec.update(
                    {c: z[c].mean() for c in ["swe", "soil", "ice", "depth", "gw"]}
                )
            hydro.append(rec)
    save(prefix + "season", season)
    save(prefix + "cycle", hydro)
    save(prefix + "years", years)
    for k, z in water.items():
        for y, v in z.groupby(z.index.year):
            row = {
                c: v[c].sum()
                for c in [
                    "precip",
                    "snow",
                    "liquid",
                    "et",
                    "surface",
                    "lateral",
                    "deep",
                    "base",
                    "delivery",
                    "exchange",
                ]
            }
            row.update(
                sept_soil=v.loc[v.index.month == 9, "soil"].mean(),
                summer_et=v.loc[v.index.month.isin([7, 8, 9]), "et"].sum(),
                peak_swe=v.swe.max(),
                depletion=v.loc[v.index.month == 4, "soil"].mean()
                - v.loc[v.index.month == 9, "soil"].mean(),
            )
            supply.append(dict(model=k, year=y, **row))
    save(prefix + "budget", supply)


def main(root):
    q = archive()
    water = {}
    ledgers = []
    passes = []
    paths = {
        "N5": ARCHIVE,
        **{NAMES.get(k, k): case_path(root, k) for k in completed(root)},
    }
    hh = None
    examples = []
    for k, folder in paths.items():
        x = pd.read_parquet(folder / "all.parquet")
        expected = CAL[366:] if k == "Q25" else CAL
        assert x.index.equals(expected) and np.isfinite(x.iloc[1:]).all().all()
        assert set(x.iloc[0].index[x.iloc[0].isna()]) == {
            "hill_gap",
            "plane_gap",
            "route_gap_m3",
        }
        assert x[["swe", "soil", "ice", "gw", "reach", "depth", "q"]].min().min() >= 0
        water[k] = x
        q[k] = x.q
        row = json.loads((folder / "summary.json").read_text())
        assert (
            abs(row["area_m2"] - AREA) < 0.1
            and row["days"] == len(expected)
            and row["ofes"] == 2335
        )
        a = pd.read_csv(folder / "audit.csv")
        assert len(a) == 601 and a.hill.is_unique and not a.trial.any()
        passes.append(a.assign(model=k))
        if not k.startswith("S"):
            assert a.filter(regex="_peak$").shape[1] == 5
            for group in ["soil", "surface", "link", "lateral", "hill"]:
                row["max_" + group + "_m3"] = a[group + "_peak"].abs().max()
        ledgers.append(dict(model=k, **row))
        for hill in (101, 561, 581):
            path = folder / f"hills/{hill}/interchange/H.pass.parquet"
            z = pd.read_parquet(
                path, columns=["year", "julian", "runvol", "sbrunv", "gwbfv"]
            )
            assert (z.year.values == expected.year).all() and (
                z.julian.values == expected.day_of_year
            ).all()
            z.index = expected
            y = z.loc["1996-12-26":"1997-01-05", ["runvol", "sbrunv", "gwbfv"]].copy()
            y.columns = ["surface_m3", "lateral_m3", "base_m3"]
            y["date"] = y.index
            examples.append(y.assign(model=k, hill=hill))
        sub = blocks(folder, k, x)
        if hh is None:
            hh = sub
        else:
            assert hh.iloc[:, :3].equals(sub.iloc[:, :3])
            hh[k] = sub[k]
    assert q.Q25.isna().equals(pd.Series(CAL.year == 1980, index=CAL))
    assert (
        np.isfinite(q.drop(columns="Q25")).all().all()
        and np.isfinite(q.Q25.iloc[366:]).all()
        and len(q) == 16802
    )
    save("passes", pd.concat(passes))
    save("closure", ledgers)
    save("daily", q.reset_index())
    phase = pd.concat(
        {
            key: water[key].loc["1981":, ["precip", "snow", "liquid", "swe", "omitted"]]
            for key in ("D25", "Q25")
        },
        axis=1,
    )
    phase.columns = ["_".join(cols) for cols in phase.columns]
    save("phase", phase.reset_index())
    save("hills", pd.concat(examples))
    models = list(q.columns[3:])
    compare(q, models)
    seasons(
        q,
        [k for k in models if k != "Q25"],
        {k: v for k, v in water.items() if k != "Q25"},
    )
    seasons(
        q.loc["1981":], models, {k: v.loc["1981":] for k, v in water.items()}, "common_"
    )
    flood(q, hh, models)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
