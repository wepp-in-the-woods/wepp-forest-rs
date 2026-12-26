"""Report the fixed hillslope sample on N5 dates and preserve mechanism checks."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from extract import ARMS, IDS, N5, calendar

DATES = {
    "cedar": ["1994-10-27", "1999-11-25", "1996-02-06", "2002-04-13"],
    "blackwood": ["1996-11-17", "1997-01-01", "2009-10-13"],
}
REF = {
    "archive": "archive",
    "active": "archive",
    "no_rain": "active",
    "raw": "active",
    "source": "raw",
}
TOTALS = [
    "precip",
    "snow",
    "liquid",
    "dswe",
    "ds",
    "et",
    "deep",
    "surface",
    "lateral",
    "base",
    "delivery",
]


def save(out, name, rows):
    pd.DataFrame(rows).to_csv(out / (name + ".csv"), index=False, float_format="%.10g")


def summarize(work, out):
    seasons = []
    checks = []
    events = []
    floods = []
    shifts_vs_archive = []
    centers = pd.read_csv(N5 / "centers.csv", parse_dates=["date"])
    masks = pd.read_csv(N5 / "masks.csv")
    for basin in IDS:
        for mode in ["D", "S"]:
            base = work / "daily" / basin
            cases = {a: base / (mode + "-" + a) for a in ARMS}
            runs = {a: pd.read_parquet(p / "land.parquet") for a, p in cases.items()}
            audit = {a: pd.read_csv(p / "audit.csv") for a, p in cases.items()}
            hills = {a: np.load(p / "states.npz")["delivery"] for a, p in cases.items()}
            for arm, x in runs.items():
                assert x.index.equals(calendar(basin))
                ref = runs[REF[arm]]
                meta = {"basin": basin, "mode": mode, "arm": arm, "reference": REF[arm]}
                au = audit[arm]
                assert au.hill.tolist() == list(IDS[basin])
                np.testing.assert_allclose(
                    au.area, audit["archive"].area, rtol=0, atol=1e-5
                )
                np.testing.assert_allclose(
                    np.average(hills[arm], axis=0, weights=au.area),
                    x.delivery,
                    atol=1e-9,
                    rtol=0,
                )
                assert (x.ice.max() > 0) == (basin == "cedar" or arm != "archive")
                delta = x.delivery - ref.delivery
                day = delta.abs().idxmax()
                archived = runs["archive"]
                contrast = x.delivery - archived.delivery
                biggest = contrast.abs().idxmax()
                most_snow = (x.swe - archived.swe).abs().idxmax()
                checks.append(
                    dict(
                        **meta,
                        hills=len(au),
                        ofes=au.ofes.sum(),
                        area_m2=au.area.sum(),
                        days=len(x),
                        peak_ice=x.ice.max(),
                        ice_days=(x.ice > 0).sum(),
                        worst_snow_mm=au.local_snow_gap.abs().max(),
                        max_pass_gap=x.pass_gap.abs().max(),
                        max_hill_gap_m3=au.hill_peak.abs().max()
                        if mode == "D"
                        else None,
                        max_soil_gap_m3=au.soil_peak.abs().max()
                        if mode == "D"
                        else None,
                        reported_remainder=x.land_remainder.sum(),
                        precip_change=(x.precip - ref.precip).sum(),
                        max_swe_delta=(x.swe - ref.swe).abs().max(),
                        max_liquid_delta=(x.liquid - ref.liquid).abs().max(),
                        max_depth_delta=(x.depth - ref.depth).abs().max(),
                        archive_largest_day=biggest.date(),
                        archive_day_delta=contrast.loc[biggest],
                        archive_delivery_change=contrast.sum(),
                        archive_largest_swe_date=most_snow.date(),
                        archive_swe_delta=x.swe.loc[most_snow]
                        - archived.swe.loc[most_snow],
                        largest_day=day.date(),
                        largest_signed_delta=delta.loc[day],
                        on_day=x.delivery.loc[day],
                        ref_day=ref.delivery.loc[day],
                        delivery_change=delta.sum(),
                        **x[TOTALS].sum().to_dict(),
                    )
                )
                for mask in masks[
                    (masks.basin == basin) & (masks.selection == "all")
                ].itertuples():
                    start, stop = mask.dates.split("..")
                    z = x.loc[start:stop]
                    assert len(z) == mask.eligible
                    for a, b in [(1, 12), (10, 11), (11, 12), (1, 3), (4, 7), (8, 10)]:
                        q = z[z.index.month.to_series().between(a, b).values]
                        if b == 11:
                            assert len(q) == 61 * q.index.year.nunique()
                        n = q.index.year.nunique()
                        seasons.append(
                            dict(
                                **meta,
                                period=mask.period,
                                months=f"{a}-{b}",
                                years=n,
                                days=len(q),
                                delta_delivery=delta.loc[q.index].sum() / n,
                                **(q[TOTALS].sum() / n).to_dict(),
                            )
                        )
                for date in DATES[basin]:
                    d = pd.Timestamp(date)
                    a = x.loc[d]
                    prev = x.loc[d - pd.Timedelta(days=1)]
                    seven = pd.date_range(d - pd.Timedelta(days=3), periods=7)
                    now = x.loc[seven, "delivery"]
                    prior = ref.loc[seven, "delivery"]
                    j = x.index.get_loc(d)
                    change = hills[arm][:, j] - hills[REF[arm]][:, j]
                    events.append(
                        dict(
                            **meta,
                            date=date,
                            delta_vs_archive=contrast.loc[d],
                            seven_vs_archive=contrast.loc[seven].sum(),
                            keff=a.keff,
                            opening_soil=prev.soil,
                            opening_ice=prev.ice,
                            opening_swe=prev.swe,
                            **a[TOTALS].to_dict(),
                            delta_delivery=delta.loc[d],
                            seven=now.sum(),
                            delta_seven=now.sum() - prior.sum(),
                            shift_days=(now.idxmax() - prior.idxmax()).days,
                            median_hill_change=np.median(change),
                            max_hill_id=au.hill.iloc[abs(change).argmax()],
                            max_hill_area_m2=au.area.iloc[abs(change).argmax()],
                            max_hill_change=change[abs(change).argmax()],
                        )
                    )
                for pool, g in centers[centers.basin == basin].groupby("pool"):
                    for n in [20, 50]:
                        days = g.nsmallest(n, "rank").date
                        periods = [
                            pd.date_range(d - pd.Timedelta(days=3), periods=7)
                            for d in days
                        ]
                        changes = []
                        baseline_changes = []
                        shift_count = 0
                        shifts = []
                        recession = []
                        for window in periods:
                            q = x.loc[window, "delivery"]
                            p = ref.loc[window, "delivery"]
                            orig = archived.loc[window, "delivery"]
                            baseline_changes.append(q.sum() - orig.sum())
                            if q.idxmax() != orig.idxmax():
                                shift_count += 1
                                if n == 50:
                                    shifts_vs_archive.append(
                                        dict(
                                            **meta,
                                            pool=pool,
                                            center=window[3].date(),
                                            archive_date=orig.idxmax().date(),
                                            date=q.idxmax().date(),
                                            archive_max=orig.max(),
                                            peak=q.max(),
                                            seven_change=q.sum() - orig.sum(),
                                        )
                                    )
                            changes.append(q.sum() - p.sum())
                            shifts.append((q.idxmax() - p.idxmax()).days)
                            recession.append((q - p).iloc[-3:].sum())
                        floods.append(
                            dict(
                                **meta,
                                pool=pool,
                                n=n,
                                shifts_vs_archive=shift_count,
                                min_seven_vs_archive=min(baseline_changes),
                                max_seven_vs_archive=max(baseline_changes),
                                mean_day=x.delivery.loc[days].mean(),
                                mean_day_delta=delta.loc[days].mean(),
                                mean_seven_delta=np.mean(changes),
                                min_seven_delta=min(changes),
                                max_seven_delta=max(changes),
                                shifts=np.count_nonzero(shifts),
                                mean_post3_delta=np.mean(recession),
                            )
                        )
    for name, rows in [
        ("shifts", shifts_vs_archive),
        ("events", events),
        ("peaks", floods),
        ("seasons", seasons),
        ("history", checks),
    ]:
        save(out, name, rows)


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
