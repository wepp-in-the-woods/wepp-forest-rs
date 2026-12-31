"""Manual Blackwood 1986 source accounting. Mass in kg until reporting."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import CASES, HERE, STORAGE, digest, original
from water import save


def verify(name, z, r, y, a):
    old = original(z, r, name)
    paths = [
        "sediment_budget.csv",
        *[
            "interchange/" + k + ".parquet"
            for k in [
                "chanwb",
                "sediment.channel.daily",
                "gauge_groundwater",
                "reach_groundwater",
                "gauge_interval",
            ]
        ],
    ]
    audit = pd.read_csv(STORAGE / "checks.csv").set_index("run").loc[name]
    hashes = {}
    for i, path in enumerate(paths):
        value = digest(old / "out" / path)
        assert value == digest(y / name / "out" / path), (name, path)
        if i < 3:
            assert value == audit[["budget_sha256", "water_sha256", "bed_sha256"][i]]
        hashes[Path(path).stem] = value
    assert np.isfinite(a).all() and a.min() >= 0
    fields = np.moveaxis(a, -1, 0)
    (
        bed,
        bh,
        susp,
        hill,
        inc,
        fresh,
        pick,
        dep,
        rej,
        out,
        oh,
        recycled,
        end,
        es,
        eh,
        sh,
        esh,
        ih,
    ) = fields
    parents = np.loadtxt(old / "runs/pw0.str", skiprows=1, dtype=int)[:, 4:7]
    np.testing.assert_array_equal(np.sort(parents[parents > 0]), np.arange(602, 916))
    load = hill.copy()
    for j, ps in enumerate(parents):
        for p in ps[ps > 0]:
            load[:, j] += out[:, p - 602]
    errors = {
        "transfer": load - inc,
        "bed": bed + dep - pick - end,
        "total": bed + susp + inc + fresh - end - es - out,
        "hill": bh + sh + ih - eh - esh - oh,
        "continuity": bed[1:] - end[:-1],
        "suspension": susp[1:] - es[:-1],
        "subsets": np.maximum.reduce([rej - dep, recycled - out, oh - out]),
    }
    check = {
        k: np.max(np.abs(v)) if k != "subsets" else max(0.0, v.max())
        for k, v in errors.items()
    }
    b = pd.read_csv(old / "out/sediment_budget.csv", engine="pyarrow").query(
        "year==1986"
    )
    np.testing.assert_array_equal(b.day, np.arange(1, 366))
    check["network"] = max(
        np.max(abs(mass.sum((1, 2)) - b[k + "_kg"].values))
        for k, mass in {
            "hills": hill,
            "detached": fresh,
            "deposited": dep,
            "released": pick,
            "outlet": out[:, -1:],
            "opening_suspended": susp,
            "closing_suspended": es,
        }.items()
    )
    assert max(check.values()) < 1e-6, check
    return dict(
        run=name, **check, source_sha256=digest(y / name / "source.bin"), **hashes
    )


def main(z, r, y, dest):
    dest.mkdir(exist_ok=True)
    daily = pd.read_csv(
        STORAGE / "daily.csv", parse_dates=["date"], index_col="date"
    ).loc["1986"]
    summaries = []
    days = []
    checks = []
    for name in CASES:
        a = np.fromfile(y / name / "source.bin", "<f8").reshape(365, 315, 5, 18)
        checks.append(verify(name, z, r, y, a))
        total = a.sum((1, 2)) / 1000
        outlet = a[:, -1].sum(1) / 1000
        np.testing.assert_allclose(
            outlet[:, 9] * 1000, daily[name + "_kg"], rtol=1e-11, atol=1e-10
        )
        df = pd.DataFrame(
            {
                "run": name,
                "event": daily.event,
                "obs": daily.observed,
                "q": daily[name],
                "obs_t": daily.observed_kg / 1000,
                "out_t": outlet[:, 9],
                "hill_out_t": outlet[:, 10],
                "recycled_t": outlet[:, 11],
                "bed_t": total[:, 0],
                "susp_t": total[:, 2],
                "hill_t": total[:, 3],
                "fresh_t": total[:, 5],
                "pickup_t": total[:, 6],
                "deposit_t": total[:, 7],
                "reject_t": total[:, 8],
                "closing_bed_t": total[:, 12],
                "closing_susp_t": total[:, 13],
            }
        )
        days.append(df.reset_index())
        for event in [*sorted(set(df.event) - {0}), "both", "CY1986"]:
            m = df.event == event if event != "CY1986" else np.ones(len(df), bool)
            if event == "both":
                m = (df.index >= "1986-02-13") & (df.index <= "1986-03-11")
            part = df.loc[m]
            assert len(part) == 1 + (part.index[-1] - part.index[0]).days
            s = part.select_dtypes("number").sum()
            first, last = part.iloc[0], part.iloc[-1]
            opening = a[m][0, :, :, 0] / 1000
            pickup = a[m][:, :, :, 6].sum(0) / 1000
            max_old = np.minimum(opening, pickup).sum()
            supply = s.hill_t + s.fresh_t + first.susp_t
            bound = supply + max_old
            change = (
                last.closing_bed_t + last.closing_susp_t - first.bed_t - first.susp_t
            )
            np.testing.assert_allclose(
                change, s.hill_t + s.fresh_t - s.out_t, atol=1e-8
            )
            assert s.out_t <= bound + 1e-8
            summaries.append(
                {
                    "run": name,
                    "event": event,
                    "start": part.index[0],
                    "end": part.index[-1],
                    "obs_Mm3": s.obs * 0.0864,
                    "model_Mm3": s.q * 0.0864,
                    "obs_mg_L": s.obs_t / (s.obs * 0.0864),
                    "model_mg_L": s.out_t / (s.q * 0.0864),
                    "obs_t": s.obs_t,
                    "out_t": s.out_t,
                    "hill_out_t": s.hill_out_t,
                    "recycled_t": s.recycled_t,
                    "hill_t": s.hill_t,
                    "fresh_t": s.fresh_t,
                    "bed_t": first.bed_t,
                    "susp_t": first.susp_t,
                    "change_t": change,
                    "pickup_t": s.pickup_t,
                    "deposit_t": s.deposit_t,
                    "reject_t": s.reject_t,
                    "all_t": supply + first.bed_t,
                    "opening_access_t": max_old,
                    "bound_t": bound,
                }
            )
    save(pd.concat(days), dest / "daily.csv")
    save(pd.DataFrame(checks), dest / "checks.csv")
    save(pd.DataFrame(summaries), dest / "events.csv")
    banks = pd.read_csv(HERE / "surveys.csv")
    paired = banks.dropna(subset=[k + y for k in "LR" for y in ("85", "86", "87")])
    rows = []
    for group, subset in [
        ("paired", paired),
        ("omit_110_115_120", paired[~paired.section.isin([110, 115, 120])]),
    ]:
        for year in ("85", "86", "87"):
            d = subset[["L" + year, "R" + year]]
            net = d.sum(axis=1)
            rows.append(
                {
                    "group": group,
                    "ending": 1900 + int(year),
                    "sections": len(d),
                    "retreating_banks": (d > 0).sum().sum(),
                    "net_mean_m": net.mean(),
                    "net_median_m": net.median(),
                    "net_positive": (net > 0).sum(),
                    "positive_m": d.clip(lower=0).sum().sum(),
                }
            )
    save(pd.DataFrame(rows), dest / "banks.csv")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
