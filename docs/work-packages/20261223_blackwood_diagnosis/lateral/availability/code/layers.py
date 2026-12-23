"""Audit observed profiles against the uninstrumented passes and hourly conservation."""

import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from common import DATES, SITES, digest, models, run, save, work

columns = [
    "year",
    "day",
    "ofe",
    "hour",
    "layer",
    "area",
    "slope",
    "length",
    "input",
    "dz",
    "opening",
    "ice",
    "wp",
    "fc",
    "ul",
    "threshold",
    "ks",
    "lateral_k",
    "hk",
    "coca",
    "cpm",
    "rock",
    "down",
    "up",
    "lat",
    "return",
    "closing",
    "postperc",
    "prelat",
]
km = ["model", "hill", "ofe", "day", "hour"]
path = work / "trace"
parts = []
verify = []
daily = []
for m in models[3:]:
    for hill in (572, 90, 417):
        label = f"{m}-{hill}"
        folder = path / label
        log = path / f"{label}.log"
        orig = run(m) / f"output/H{hill}.hbp"
        hbp = folder / orig.name
        assert hbp.exists()
        sha = digest(hbp)
        assert sha == digest(orig), label
        verify.append(
            {
                "model": m,
                "hill": hill,
                "trace_sha256": sha,
                "hbp_matched": orig.exists(),
            }
        )
        z = pd.DataFrame(
            [json.loads(line[3:]) for line in log.open() if line.startswith("BW,")],
            columns=columns,
        )
        z[columns[:5]] = z[columns[:5]].astype(int)
        z["hill"] = hill
        z["model"] = m
        a = z.groupby(["day", "hour", "ofe"])
        assert (
            len(a) == 38 * 24 * SITES.at[hill, "size"]
            and z.ice.eq(0).all()
            and z.input.ge(0).all()
        )
        assert z.layer.eq(a.cumcount() + 1).all()
        # Before withdrawal the redistribution step has filled overflowing layers exactly.
        z["pre"] = z.prelat + a.up.shift(-1, fill_value=0)
        z.loc[z.up > 0, "pre"] = z.loc[z.up > 0, "ul"]
        z["supported"] = a.pre.shift(-1, fill_value=0) >= a.ul.shift(-1, fill_value=0)
        z["eligible"] = z.supported & (z.pre >= z.threshold)
        assert not ((z.lat > 0) & ~z.eligible).any()
        z["direct"] = (
            z.input
            * z.dz.where(z.layer <= 2, 0)
            / z.dz.where(z.layer <= 2, 0)
            .groupby([z.day, z.hour, z.ofe])
            .transform("sum")
        )
        z["evap"] = z.postperc - z.prelat
        z["net_down"] = z.down - a.up.shift(-1, fill_value=0)
        z["residual"] = (
            z.opening
            + z.direct
            + a.net_down.shift(1, fill_value=0)
            - z.net_down
            - z.evap
            - z.lat
            - z["return"].where(z.layer == 1, 0)
            - z.closing
        )
        assert (
            z.residual.abs() <= 16 * np.finfo(float).eps * (z.dz + z.input)
        ).all(), z.loc[z.residual.abs().idxmax()]
        z["sat"] = z.pre / z.ul
        z["date"] = pd.Timestamp("2005-01-01") + pd.to_timedelta(z.day - 1, unit="D")
        parts.append(z)

        # Direct daily water accounting includes end-of-day root use after the hourly soil trace.
        def table(kind, folder=folder):
            a = (
                pq.ParquetFile(folder / f"interchange/H.{kind}.parquet")
                .read(use_threads=False)
                .to_pandas()
            )
            a["date"] = pd.to_datetime(
                {"year": a.year, "month": a.month, "day": a.day_of_month}
            )
            return a

        wat = table("wat")
        toe = wat.OFE.max()
        flow = table("pass")
        assert flow.date.tolist() == DATES.tolist()
        harea = wat[wat.julian.eq(1) & wat.year.eq(1980)].Area.sum()
        wat = wat[wat.OFE == toe].copy()
        assert wat.date.tolist() == DATES.tolist()
        d = flow[["date", "runvol", "sbrunv", "gwbfv", "gwdsv"]].reset_index(drop=True)
        d.columns = ["date", "surface", "lateral", "base", "seep"]
        d[["surface", "lateral", "base", "seep"]] *= 1000 / harea
        d["supply"] = d.surface + d.lateral + d.base
        d["model"] = m
        d["hill"] = hill
        for k in [
            "P",
            "RM",
            "Dp",
            "Ep",
            "Es",
            "Er",
            "Snow-Water",
            "frozwt",
            "SoilWaterTotal",
        ]:
            d[k] = wat[k].to_numpy()
        d["et"] = d.Ep + d.Es + d.Er
        d["gain"] = d.SoilWaterTotal.diff()
        check = z[z.ofe == toe].groupby("date").lat.sum() * 1000
        np.testing.assert_allclose(
            check.values,
            wat.set_index("date").loc[check.index, "latqcc"].values,
            rtol=2e-6,
            atol=1e-6,
        )
        daily.append(d)
b = pd.concat(parts, ignore_index=True)
save(pd.DataFrame(verify), "trace-check")
save(b, "layers")
g = b.groupby(km, sort=False)
t = g[["date", "input", "return"]].first()
t["lateral"] = g.lat.sum()
t["deep"] = g.down.last()
t["mask"] = b.eligible.mul(2 ** (b.layer - 1)).groupby([b[k] for k in km]).sum()
t["opening"] = g.opening.sum()
t["closing"] = g.closing.sum()
t["evap"] = g.evap.sum()
t["top200"] = b.opening.where(b.layer <= 2, 0).groupby([b[k] for k in km]).sum()
t["lower"] = t.opening - t.top200
t["surface_donor"] = b.lat.where(b.layer == 1, 0).groupby([b[k] for k in km]).sum()
t["bottom_donor"] = g.lat.last()
for j in range(1, 7):
    v = b[b.layer == j].set_index(km)
    for field in [
        "opening",
        "direct",
        "up",
        "down",
        "net_down",
        "closing",
        "lat",
        "pre",
        "ul",
    ]:
        t[f"{field}{j}"] = v[field]
t = t.reset_index()
fields = [c for c in t if c not in km + ["date", "mask"]]
t[fields] *= 1000
t["top_only"] = (t["mask"] == 1) & (t.lateral > 0)
save(t, "hours-mm")
save(t[(t.hill == 572) & (t.day == 139)], "h572-event")
save(t[(t.hill == 572) & (t.day == 138)], "h572-prior")
daily = pd.concat(daily, ignore_index=True)
save(daily[daily.date.between("2005-04-19", "2005-05-26")], "hill-days")
rows = []
for (m, h), v in daily.groupby(["model", "hill"]):
    v = v.set_index("date")
    for name, x in [
        ("1982-2025", v.loc["1982":]),
        ("antecedent", v.loc["2005-04-19":"2005-05-18"]),
        ("storm", v.loc[["2005-05-19"]]),
        ("week", v.loc["2005-05-16":"2005-05-22"]),
        ("after", v.loc["2005-05-20":"2005-05-26"]),
    ]:
        rows.append(
            dict(
                model=m,
                hill=h,
                period=name,
                days=len(x),
                **x[
                    [
                        "surface",
                        "lateral",
                        "base",
                        "supply",
                        "seep",
                        "P",
                        "RM",
                        "et",
                        "Dp",
                        "gain",
                    ]
                ]
                .sum()
                .to_dict(),
                peak_lateral=x.lateral.max(),
                peak_lateral_day=x.lateral.idxmax(),
                start_swe=v.at[x.index[0] - pd.Timedelta(days=1), "Snow-Water"],
                end_swe=x["Snow-Water"].iloc[-1],
            )
        )
save(pd.DataFrame(rows), "hill-periods")
q = t[(t.day == 139) & (t.hill == 572)]
print(
    q[q.hour.isin([1, 13, 14])][
        [
            "model",
            "hour",
            "input",
            "top200",
            "lower",
            "opening2",
            "down2",
            "up2",
            "net_down2",
            "lateral",
            "mask",
        ]
    ]
    .round(4)
    .to_string(index=False)
)
print(
    q.groupby("model")[
        [
            "input",
            "lateral",
            "surface_donor",
            "bottom_donor",
            "top_only",
            "net_down2",
            "return",
        ]
    ]
    .sum()
    .round(4)
    .to_string()
)
print("Worst layer closure mm", 1000 * b.residual.abs().max())
