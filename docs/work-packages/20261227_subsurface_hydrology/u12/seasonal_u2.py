"""Audit the full 1980 histories. Reuse archived reference reductions read-only."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from experiment import GROUP, PROFILES
from pin import ARCH, path
from reduce import ARCHIVE, PANEL, TERMS, checksame, compare, measure, save, standard


def hourly(p, h, area):
    rows = pd.read_csv(
        io.BytesIO(
            subprocess.check_output([ARCHIVE / "hours", p / f"hills/{h}/H{h}.hbp"])
        )
    )
    dates = pd.to_datetime((rows.year * 1000 + rows.julian).astype(str), format="%Y%j")
    x = rows.assign(date=dates).pivot(index="date", columns="hour", values="surface_m3")
    return x * 1000 / area


def main(w, profiles=PROFILES):
    records = []
    contrasts = []
    cycles = []
    days = []
    controls = []
    first = []
    for b, h in profiles:
        print(b, h, flush=True)
        if h == 1:
            PANEL.at[(b, h), "area_m2"] = 12800
        tag = "localplane" if h == 1 else "local"
        key = {"basin": b, "hill": h}
        for mode in "DS":
            p = path(w, tag, b, h, mode)
            _meta, s, x, c = measure((w, tag, b, h, mode, "supply"))
            with (p / "err").open("rb") as f:
                f.seek(-150, 2)
                s["wall_s"] = float(f.read().splitlines()[-1].split()[1])
            ts = pd.to_datetime(
                ["1997-01-01", "1997-01-02"]
                if b == "blackwood"
                else [
                    "1994-10-26",
                    "1994-10-27",
                    "1997-03-02",
                    "1999-11-25",
                    "2002-01-25",
                ]
            )
            cols = ["rain_melt", "swe", "ice", "stock", *TERMS, "peak", "hour"]

            def dates(df, t, ts=ts, cols=cols, key=key):
                controls.append(
                    df.loc[ts, cols]
                    .rename_axis("date")
                    .reset_index()
                    .assign(**key, arm=t)
                )

            dates(x, mode)
            if mode == "D":
                q = (
                    path(GROUP, tag, b, h, mode)
                    if h == 1
                    else path(ARCH, "flux", b, h, mode)
                )
                s["matched_files"] = checksame(p, q)
                records.append(s)
                continue
            q = path(GROUP, tag, b, h, mode)
            ref = pd.read_parquet(q / "daily.parquet")
            old = {"hill": h, "area": s["area"]}
            orig = standard(q, old, ref)
            pd.testing.assert_index_equal(x.index, ref.index)
            dates(ref, "prior S")
            diff = compare(x, ref)
            contrasts.append(diff.assign(**key))
            # Retain every mask restart and its chronological disposition.
            sets = []
            for rows in [orig, c]:
                sets.append(set(zip(rows.year, rows.day)))
            for label, rows in zip(["prior", "supply"], [orig, c]):
                for row in rows.to_dict("records"):
                    d = (row["year"], row["day"])
                    state = (
                        "both"
                        if d in sets[0] & sets[1]
                        else "removed"
                        if label == "prior"
                        else "new"
                    )
                    cycles.append(
                        dict(
                            **key,
                            arm=label,
                            state=state,
                            **{
                                k: row[k]
                                for k in (
                                    "year",
                                    "day",
                                    "pass_index",
                                    "period",
                                    "cell",
                                    "hour",
                                    "delta_mm",
                                )
                            },
                        )
                    )
            for y, j in sorted(set.union(*sets)):
                day = pd.Timestamp(y, 1, 1) + pd.Timedelta(j - 1, "D")
                days.append(
                    dict(
                        **key,
                        date=day.date(),
                        prior=(y, j) in sets[0],
                        supply=(y, j) in sets[1],
                        surface_change=x.at[day, "surface"] - ref.at[day, "surface"],
                        peak_change=x.at[day, "peak"] - ref.at[day, "peak"],
                    )
                )
            a = hourly(p, h, s["area"]).reindex(x.index, fill_value=0)
            r = hourly(q, h, s["area"]).reindex(x.index, fill_value=0)
            vals = (a - r).to_numpy()
            # Full histories, including spin-up and the Cedar buffer year.
            mask = np.flatnonzero(vals)

            def event(k, kind, key=key, x=x, r=r, a=a, vals=vals):
                i, j = divmod(int(k), 24)
                first.append(
                    dict(
                        **key,
                        kind=kind,
                        date=x.index[i].date(),
                        hour=j + 1,
                        prior=r.iat[i, j],
                        supply=a.iat[i, j],
                        change=vals[i, j],
                    )
                )

            if len(mask):
                event(mask[0], "first")
                event(abs(vals).argmax(), "largest")
            year = 2002 if b == "cedar" else 2025
            z = ref.loc["1982" : str(year)]
            for k in TERMS:
                s["prior_" + k] = z[k].sum() / z.index.year.nunique()
            both = (x.peak > 0) & (ref.peak > 0)
            s.update(
                prior_peak=z.peak.max(),
                prior_cycles=len(orig),
                prior_days=len(sets[0]),
                common=len(set.intersection(*sets)),
                shared_wet=both.sum(),
                shifted=(both & (x.hour != ref.hour)).sum(),
                gained=((x.peak > 0) & (ref.peak == 0)).sum(),
                lost=((x.peak == 0) & (ref.peak > 0)).sum(),
            )
            records.append(s)
    for name, data in [
        ("runs", records),
        ("cycles", cycles),
        ("cycle_days", days),
        ("controls_daily", controls),
        ("differences", contrasts),
        ("departures", first),
    ]:
        df = (
            pd.concat(data) if isinstance(data[0], pd.DataFrame) else pd.DataFrame(data)
        )
        save(df, w / (name + ".csv"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
