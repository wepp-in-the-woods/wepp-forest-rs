"""Compare routed daily flows, storage, seasonal water partition and per-hill effects."""

import numpy as np
import pandas as pd
from common import (
    COLUMNS,
    DATES,
    FACT,
    PASS,
    SCORED,
    cal,
    dest,
    flow,
    lat,
    models,
    save,
)
from water import periods


def series(name):
    if name == "F" or name == "S10":
        z = np.load(cal / "spring/full/totals.npz")[name[0]]
    elif name == "S25":
        z = np.load(cal / "lateral/K25/total.npy")
    else:
        z = np.load(name + ".npy")
    z = pd.DataFrame(z, index=DATES, columns=COLUMNS) / FACT
    z["supply"] = z[PASS].sum(axis=1)
    z["gain"] = z.soil.diff()
    return z


if __name__ == "__main__":
    water = []
    months = []
    years = pd.read_csv(dest / "years.csv")
    q = pd.read_csv(dest / "discharge.csv", parse_dates=["date"], index_col="date")
    cols = [
        "supply",
        "surface",
        "lateral",
        "base",
        "seep",
        "liquid",
        "precip",
        "et",
        "deep",
        "gain",
    ]
    frames = {m: series(m) for m in models}
    for m, d in frames.items():
        for label, sel in periods.items():
            x = d[sel]
            row = {
                "period": label,
                "model": m,
                "days": len(x),
                "years": x.index.year.nunique(),
            }
            row.update({f + "_mm": x[f].sum() / row["years"] for f in cols})
            row["soil_mm"] = x.soil.mean()
            row["swe_mm"] = x.swe.mean()
            water.append(row)
        for month, x in d.loc[SCORED].groupby(SCORED.month):
            y = q.loc[x.index]
            months.append(
                dict(
                    model=m,
                    month=month,
                    soil_mm=x.soil.mean(),
                    swe_mm=x.swe.mean(),
                    **{f + "_mm": x[f].sum() / 44 for f in cols},
                    **flow(y[m], y.obs),
                )
            )
    save(pd.DataFrame(water), "water")
    save(pd.DataFrame(months), "months")
    tables = {
        m: pd.read_csv(dest / f"hill-water-{m}.csv").set_index(["period", "hill"])
        for m in models[3:]
    }
    pp = [
        ("D10", "D25"),
        ("D10", "C10"),
        ("D25", "C25"),
        ("C10", "C25"),
        ("D10", "C25"),
    ]
    delta = []
    effects = []
    for old, new in pp:
        o = tables[old]
        n = tables[new]
        assert o.index.equals(n.index)
        a = years[years.model == old].set_index("year")
        b = years[years.model == new].set_index("year")
        for label, sel in periods.items():
            z = q.loc[DATES[sel]]
            aa = frames[old].loc[z.index]
            bb = frames[new].loc[z.index]
            row = {"old": old, "new": new, "period": label}
            for f in ["supply", "surface", "lateral", "base", "soil", "et", "deep"]:
                r = bb[f] - aa[f]
                dt = r.abs().idxmax()
                row.update(
                    {
                        f + "_date": dt,
                        f + "_old_mm": aa.at[dt, f],
                        f + "_new_mm": bb.at[dt, f],
                        f + "_difference_mm": r.sum() if f != "soil" else r.mean(),
                    }
                )
            row["sse_difference"] = (
                ((z[new] - z.obs) ** 2) - ((z[old] - z.obs) ** 2)
            ).sum()
            if label == "Apr-Jul":
                row["earlier_years"] = (b.lag_d < a.lag_d).sum()
                row["closer_years"] = (b.lag_d.abs() < a.lag_d.abs()).sum()
                row["better_years"] = (b.sse < a.sse).sum()
            delta.append(row)
            for f in ["surface", "lateral", "supply", "et", "deep", "storage_gain"]:
                field = f + "_m3"
                v = n.loc[label, field] - o.loc[label, field]
                j = v.abs().idxmax()
                effects.append(
                    {
                        "old": old,
                        "new": new,
                        "period": label,
                        "measure": f,
                        "hills_increased": (v > 0).sum(),
                        "hills_decreased": (v < 0).sum(),
                        "same": (v == 0).sum(),
                        "delta_m3": v.sum(),
                        "gross_abs_change_m3": v.abs().sum(),
                        "largest_hill": j,
                        "largest_delta_m3": v.at[j],
                    }
                )
            assert np.isclose(
                (n.loc[label, "supply_m3"] - o.loc[label, "supply_m3"]).sum() / FACT,
                row["supply_difference_mm"],
                rtol=1e-7,
                atol=1e-6,
            )
    save(pd.DataFrame(delta), "water-differences")
    save(pd.DataFrame(effects), "spatial")
    # Check annual weighted totals against the historical reports, per period.
    v = pd.DataFrame(water)
    ref = pd.read_csv(lat / "water.csv")
    for name, key in zip(models[:5], ["F", "S", "K25", "D", "D25"]):
        for period in ["annual", "Apr-Jul", "Apr-May", "Jun-Jul"]:
            subset = [
                "supply_mm",
                "surface_mm",
                "lateral_mm",
                "base_mm",
                "liquid_mm",
                "et_mm",
                "deep_mm",
            ]
            np.testing.assert_allclose(
                v[(v.model == name) & (v.period == period)][subset],
                ref[(ref.model == key) & (ref.period == period)][subset],
                rtol=1e-10,
            )
    audit = pd.concat([pd.read_csv(dest / f"audit-{m}.csv") for m in models[1:]])
    assert (
        audit.days.eq(16802).all()
        and audit[audit["mode"].isin(["C10", "C25"])].model_sha256.nunique() == 1
    )
    save(audit, "runs")
    print(
        v[v.period.isin(["annual", "Apr-Jul"])][
            [
                "period",
                "model",
                "surface_mm",
                "lateral_mm",
                "base_mm",
                "liquid_mm",
                "et_mm",
                "supply_mm",
                "soil_mm",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
