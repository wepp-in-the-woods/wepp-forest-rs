"""November–December attribution on the archived calibrated calendar."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CAL = HERE.parent / "calibrated"
S8 = HERE.parents[1] / "20261222_s8_blackwood/calibration"
sys.path.insert(0, str(S8))
from floods import observed_events

AREA = pd.read_csv(S8 / "areas.csv").area_m2.sum()
M3_MM = AREA / 1000
DAY = 86400
DATES = pd.date_range("1980-01-01", "2025-12-31")
ND = DATES[(DATES.year >= 1982) & (DATES.month >= 11)]
NAMES = {"S": "standard", "D": "distributed"}
EVENT = pd.date_range("2002-11-06", "2002-11-12")
BANDS = ["input", "lag1-2", "lag3-6", "lag7+"]


def dated(p):
    return pd.read_csv(p, index_col="date", parse_dates=["date"])


def write(frame, dest, name):
    frame.to_csv(dest / (name + ".csv"), index=False, float_format="%.12g")


def within(dates):
    return ND.isin([d + pd.Timedelta(days=i) for d in dates for i in range(-3, 4)])


def recent(s):
    # Count backwards over the continuous record, including October.
    x = s.gt(0)
    return (~x).groupby(x.cumsum()).cumsum().loc[ND]


def calendar(root):
    q = dated(CAL / "daily.csv")
    assert q.index.equals(DATES[DATES.year >= 1982])
    water = {k: dated(root / f"{k}.csv") for k in "FSD"}
    for z in water.values():
        assert z.index.equals(DATES) and (z[["liquid", "precip"]] >= 0).all().all()
        assert np.isfinite(z.values).all() and z.tile.eq(0).all()
    days = q.loc[ND].copy()
    ranks = {
        k: observed_events(days[k].loc[: q.index[-4]]) for k in ("obs", "F", "S", "D")
    }
    ref = dated(CAL / "events.csv").query("model=='F' and pool=='Nov-Dec'")
    assert ranks["obs"].equals(ref.index)
    for n in (20, 50):
        days[f"obs{n}"] = within(ranks["obs"][:n])
        days[f"any{n}"] = np.logical_or.reduce([within(r[:n]) for r in ranks.values()])
    for field in ("liquid", "precip"):
        days[field + "_lag"] = recent(
            pd.concat([z[field] for z in water.values()], axis=1).max(axis=1)
        )
    return days, water


def bands(lag):
    return pd.cut(lag, [-1, 0, 2, 6, np.inf], labels=BANDS)


def recessions(q, dest):
    spells = []
    for clock in ["liquid", "precip"]:
        lag = q[clock + "_lag"]
        for start in ND[lag.eq(0) & lag.shift(-7).eq(7)]:
            days = pd.date_range(start, periods=8)
            if not days.isin(ND).all() or q.loc[days, "obs20"].any():
                continue
            r = q.loc[days]
            assert list(r[clock + "_lag"]) == list(range(8))
            for k in ["obs", "F", "S", "D"]:
                flows = r[k].to_numpy()
                spells.append(
                    dict(
                        clock=clock,
                        date=start,
                        model=k,
                        estimated=r.estimated.any(),
                        flagged=r.F_flag.any(),
                        ratio=flows[-1] / flows[0],
                        **{f"q{i}_m3_s": v for i, v in enumerate(flows)},
                    )
                )
    write(pd.DataFrame(spells), dest, "spells")


def main(root, dest):
    dest.mkdir(exist_ok=True)
    q, water = calendar(root)
    recessions(q, dest)
    rows = []
    stock = []
    examples = []
    prior = pd.read_csv(CAL / "season.csv")
    for k, z in water.items():
        y = z.loc[ND].copy()
        for f in ["soil", "swe", "ice"]:
            y["enter_" + f] = z[f].shift().loc[ND]
        y["outlet"] = q[k] * DAY / M3_MM
        y["gauge"] = q.obs * DAY / M3_MM
        y["gap"] = y.outlet - y.gauge
        y["route"] = y.outlet - y.delivery
        y["change"] = y.soil - y.enter_soil
        y["lag"] = recent(z.liquid)
        y["model"] = k
        for n in (20, 50):
            ref = prior.query("model==@k and n==@n and group=='outside'").iloc[0]
            sub = y[~q[f"obs{n}"]]
            assert len(sub) == ref.days
            np.testing.assert_allclose(
                [sub.lateral.sum() / 44, sub.gap.sum() * M3_MM],
                [ref.lateral_mm, ref.excess_m3],
                rtol=1e-9,
            )
        outside = ~q.obs20
        baseline = y.gap[outside].sum()
        for group, mask in {
            "season": np.ones(len(q), dtype=bool),
            "outside": outside,
            "model_weeks": outside & q.any20,
            "outside_all": ~q.any20,
            "outside50": ~q.obs50,
            "outside_all50": ~q.any50,
            "unflagged": outside & ~q.estimated & ~q.F_flag,
            "own_clock": outside,
            "precip_clock": outside,
            "november": outside & (ND.month == 11),
            "december": outside & (ND.month == 12),
        }.items():
            clock = {"own_clock": y.lag, "precip_clock": q.precip_lag}.get(
                group, q.liquid_lag
            )
            for band, sel in [("total", mask)] + [
                (b, mask & (bands(clock) == b)) for b in BANDS
            ]:
                t = y[sel]
                yr = t.gap.groupby(t.index.year).sum()
                sums = (
                    t[
                        [
                            "gauge",
                            "outlet",
                            "gap",
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "route",
                            "liquid",
                            "change",
                            "deep",
                            "et",
                        ]
                    ].sum()
                    * M3_MM
                )
                rows.append(
                    dict(
                        model=k,
                        group=group,
                        band=band,
                        days=len(t),
                        years=len(yr),
                        positive_years=(yr > 0).sum(),
                        over_days=t.gap.gt(0).sum(),
                        share_outside_pct=100 * t.gap.sum() / baseline,
                        **sums.add_suffix("_m3"),
                    )
                )
        # Pre-event soil and recent supply are non-overlapping time measurements.
        a = y[outside].copy()
        a["start"] = z.soil.shift(3)
        a["supply"] = z.liquid.rolling(3).sum()
        for (strong, wet), t in a.groupby(
            [a.supply >= a.supply.quantile(0.75), a.start >= a.start.median()]
        ):
            stock.append(
                {
                    "model": k,
                    "top_quarter_supply": strong,
                    "upper_half_stock": wet,
                    "days": len(t),
                    "supply_q75_mm": a.supply.quantile(0.75),
                    "stock_median_mm": a.start.median(),
                    "supply_mm": t.supply.mean(),
                    "opening_mm": t.start.mean(),
                    "lateral_mm": t.lateral.mean(),
                    "excess_m3": t.gap.sum() * M3_MM,
                }
            )
        sub = y[outside]
        sel = set(EVENT) | {
            sub.gap.idxmax(),
            sub.gap.idxmin(),
            sub.lateral.idxmax(),
            sub.lateral.sub(sub.gauge).idxmax(),
        }
        examples.append(y.loc[sorted(sel)].rename_axis("date").reset_index())
        for col in [
            "lateral",
            "surface",
            "liquid",
            "precip",
            "enter_soil",
            "enter_swe",
            "base",
            "deep",
            "route",
        ]:
            q[k + "_" + col] = y[col]
    write(pd.DataFrame(rows), dest, "volumes")
    write(pd.DataFrame(stock), dest, "storage")
    write(pd.concat(examples), dest, "cases")
    write(q.reset_index(), dest, "daily")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
