"""Compare continuous predictions and isolate what the imposed SWE endpoints concealed."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from measure_surface import CODES, DATES, EVAL, HERE, KEYS, LAWS, SITES, WY, logs

sys.path.insert(0, str(HERE.parent / "mixing"))

# isort: split
from summarize import Intervals

MAIN = "hp-daily"
PREVIOUS = HERE.parent / "mixing"


def isolate(work, archive, site, e):
    """Assign the opening column to the base. Never change the imposed model water fluxes."""
    rel = Path(str(site)) / ("D-" + MAIN) / "zero"
    with logs(
        work / "creep" / rel, (archive / "creep" / rel).with_name("zero-audit")
    ) as (_, folder):
        hours = np.fromfile(folder / "hours.bin", dtype="<f8").reshape(-1, 16)
        t = np.fromfile(folder / "temperature.bin", dtype="<f8").reshape(-1, 5)
    index = DATES[CODES.get_indexer(hours[::24, 0])]
    results = []
    for row in e.itertuples():
        at = index.get_loc(row.start) * 24
        stop = (index.get_loc(row.end) + 1) * 24
        assert stop - at == 24 * (row.gains + row.dry_days)
        # Parallel columns: mixed control, complete isolation, strain remap,
        # strain + burial. Use the one-layer hourly ice temperature in all.
        mass, depth = hours[at, 4] * 1000, hours[at, 6]
        base = np.full(4, mass)
        lower = np.full(4, depth)
        upper = np.zeros(4)
        top = np.zeros(4)
        for k in range(at, stop):
            _, _, p, r, i0, _, _, _m, i, _, d, *_ = hours[k]
            fresh = 1000 * (p - r)

            def compress(h, w, load, temp):
                if w == 0:
                    return 0.0
                c = 0.023 * 250 * 9.80665 * load * 3600 / 7622370
                density = w / h
                return w / (
                    density + np.log1p(c * np.exp(0.1 * temp - 0.023 * density)) / 0.023
                )

            for j in range(4):
                b = compress(lower[j], base[j], top[j] + base[j] / 2, t[k, 1])
                u = compress(upper[j], top[j], top[j] / 2, t[k, 1])
                keep = 1.0
                if j >= 2 and upper[j] > 0:
                    keep = u / upper[j]
                    if j == 3:
                        keep *= top[j] / (top[j] + fresh)
                # Proportional release, capped by opening ice in the archive.
                share = i / (i0 + p - r)
                if j == 0:
                    lower[j] = (b + fresh / 100) * share
                    base[j] = 1000 * i
                else:
                    lower[j] = (b + (1 - keep) * u) * share
                    base[j] = (base[j] + (1 - keep) * top[j]) * share
                    upper[j] = (keep * u + fresh / 100) * share
                    top[j] = (keep * top[j] + fresh) * share
            assert abs(lower[0] - d) <= 128 * (k - at + 1) * np.finfo(float).eps * max(
                depth, d
            )
        np.testing.assert_allclose(base + top, 1000 * i, rtol=2e-12)
        results.append(lower + upper)
    return np.array(results)


def events(work, archive):
    e = pd.read_csv(PREVIOUS / "events.csv", parse_dates=["start", "end"])
    result = []
    for site, x in e.groupby("site"):
        d = pd.read_parquet(work / f"{site}-{MAIN}.parquet")
        open_date = x.start - pd.Timedelta(days=1)
        trans = x.start + pd.to_timedelta(x.gains - 1, unit="D")
        z = x[
            [
                "site",
                "event",
                "start",
                "end",
                "year",
                "gains",
                "dry_days",
                "within",
                "cold",
            ]
        ].copy()
        for k in ["obs", *LAWS]:
            for label, date in [("open", open_date), ("gain", trans), ("end", x.end)]:
                z[k + "_" + label] = d[k].d.loc[date].to_numpy()
                if k in ["obs", "creep"]:
                    z[k + "_swe_" + label] = d[k].s.loc[date].to_numpy()
            if k in LAWS[1:]:
                z[k + "_upper_share"] = (d[k].top_s / d[k].s).loc[open_date].to_numpy()
        np.testing.assert_allclose(z.obs_end, x.end_d1)
        np.testing.assert_allclose(z.creep_end, x.end_raw1, atol=0.51e-9)
        forced = isolate(work, archive, site, x)
        np.testing.assert_allclose(forced[:, 0], x.end_raw1, atol=0.51e-9)
        z[["isolated_open", "reset_strain_open", "reset_burial_open"]] = np.repeat(
            z[["creep_open"]].values, 3, axis=1
        )
        z[["isolated_end", "reset_strain_end", "reset_burial_end"]] = forced[:, 1:]
        for label, k in [("matched_one", "bulk"), ("matched_two", "layer")]:
            z[label + "_open"] = x.initial_depth
            z[label + "_gain"] = x["gain_" + k]
            z[label + "_end"] = x["end_" + k]
        result.append(z)
    return pd.concat(result, ignore_index=True)


def compare(e, ci):
    for site, area in [("all", e), *e.groupby("site")]:
        for group, x in [
            ("all", area),
            ("cold", area[area.cold]),
            ("within", area[area.within]),
            ("both", area[area.cold & area.within]),
        ]:
            for label, start, last in [
                ("end", None, "end"),
                ("sequence", "open", "end"),
                ("gain", "open", "gain"),
                ("dry", "gain", "end"),
            ]:

                def error(name, x=x, start=start, last=last):
                    z = x[name + "_" + last] - x["obs_" + last]
                    if start:
                        z = z - (x[name + "_" + start] - x["obs_" + start])
                    return z * 100

                trials = [*LAWS, "matched_one", "matched_two"]
                if label in ("end", "sequence"):
                    trials += ["isolated", "reset_strain", "reset_burial"]
                for law in trials:
                    ref = "matched_one" if law.startswith("matched") else "creep"
                    v = error(law)
                    diff = v.abs() - error(ref).abs()
                    low, high = ci.estimate(diff, x.year)
                    yield {
                        "site": site,
                        "group": group,
                        "target": label,
                        "law": law,
                        "ref": ref,
                        "n": len(x),
                        "years": x.year.nunique(),
                        "mae_cm": v.abs().mean(),
                        "bias_cm": v.mean(),
                        "delta_mae_cm": diff.mean(),
                        "low": low,
                        "high": high,
                        "better": (diff < 0).sum(),
                        "worse": (diff > 0).sum(),
                    }


def budget(events, ci):
    # Per-stage identity: delta depth = mass change at opening density
    # plus the change in specific volume at closing mass.
    for site, area in [("all", events), *events.groupby("site")]:
        for group, x in [
            ("all", area),
            ("cold", area[area.cold]),
            ("within", area[area.within]),
            ("both", area[area.cold & area.within]),
        ]:
            for label, first, last in [
                ("gain", "open", "gain"),
                ("dry", "gain", "end"),
                ("sequence", "open", "end"),
            ]:
                observed = x["obs_swe_" + last] - x["obs_swe_" + first]
                for k in ["obs", *LAWS]:
                    source = "obs" if k == "obs" else "creep"
                    a = x[source + "_swe_" + first]
                    b = x[source + "_swe_" + last]
                    assert (a > 0).all() and (b > 0).all()
                    d0 = x[k + "_" + first] * 100
                    d1 = x[k + "_" + last] * 100
                    change = b - a
                    structural = b * (d1 / b - d0 / a)
                    mass_term = change * d0 / a
                    np.testing.assert_allclose(
                        mass_term + structural, d1 - d0, atol=1e-11
                    )
                    low, high = ci.estimate(change - observed, x.year)
                    yield {
                        "site": site,
                        "group": group,
                        "stage": label,
                        "law": k,
                        "n": len(x),
                        "delta_swe_mm": change.mean(),
                        "swe_bias_mm": (change - observed).mean(),
                        "low": low,
                        "high": high,
                        "delta_depth_cm": (d1 - d0).mean(),
                        "mass_cm": mass_term.mean(),
                        "structure_cm": structural.mean(),
                    }


def dry_loss(e, ci):
    for group, x in [("all", e), ("both", e[e.within & e.cold])]:
        excess = x.creep_swe_gain > x.obs_swe_gain
        for label, z in [("all", x), ("above", x[excess]), ("at_or_below", x[~excess])]:
            obs = z.obs_swe_end - z.obs_swe_gain
            sim = z.creep_swe_end - z.creep_swe_gain
            diff = sim - obs
            low, high = ci.estimate(diff, z.year)
            yield {
                "group": group,
                "opening": label,
                "n": len(z),
                "opening_bias_mm": (z.creep_swe_gain - z.obs_swe_gain).mean(),
                "model_mm": sim.mean(),
                "obs_mm": obs.mean(),
                "bias_mm": diff.mean(),
                "low": low,
                "high": high,
                "median_error_mm": diff.median(),
                "more_loss": (diff < 0).sum(),
                "same_loss": (diff == 0).sum(),
            }


def annual(work):
    rows = []
    for case in KEYS:
        years = []
        for site in SITES.index:
            x = pd.read_parquet(work / f"{site}-{case}.parquet").loc[EVAL]
            o = x.obs
            for year in np.unique(WY):
                keep = WY == year
                if not o.d[keep].count():
                    continue
                for k in LAWS:
                    err = x[k].d[keep] - o.d[keep]
                    years.append(
                        {
                            "year": year,
                            "site": site,
                            "law": k,
                            "n": err.count(),
                            "abs": err.abs().sum(),
                        }
                    )
        z = pd.DataFrame(years)
        ci = Intervals(z)
        for site, x in [("all", z), *z.groupby("site")]:
            b = x[x.law == "creep"]
            for k in LAWS:
                v = x[x.law == k]
                change = v["abs"].to_numpy() - b["abs"].to_numpy()
                stats = (
                    pd.DataFrame({"change": change, "year": v.year, "n": v.n})
                    .groupby("year")
                    .sum()
                    .reindex(ci.years, fill_value=0)
                )
                delta, n = (ci.counts @ stats.to_numpy()).T
                low, high = np.quantile(delta[n > 0] / n[n > 0], [0.025, 0.975])
                rows.append(
                    {
                        "case": case,
                        "site": site,
                        "law": k,
                        "n": v.n.sum(),
                        "years": v.year.nunique(),
                        "mae_m": v["abs"].sum() / v.n.sum(),
                        "delta_m": change.sum() / v.n.sum(),
                        "low": low,
                        "high": high,
                        "better": (stats.change < 0).sum(),
                        "worse": (stats.change > 0).sum(),
                    }
                )
    return rows


if __name__ == "__main__":
    work, archive = map(Path, sys.argv[1:])
    e = events(work, archive)
    for k, rows in [
        ("events", e),
        ("dry", dry_loss(e, Intervals(e))),
        ("budget", budget(e, Intervals(e))),
        ("contrasts", compare(e, Intervals(e))),
        ("depth", annual(work)),
    ]:
        pd.DataFrame(rows).to_csv(
            HERE / (k + ".csv"), index=False, float_format="%.10g"
        )
