"""Paired changes in plant demand, soil stocks, delivery and annual budgets."""

import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import LEVELS, ROOTS, cases
from summary import events, panel, years

CENTERS = pd.read_csv(ROOTS.parent / "n5/centers.csv", parse_dates=["date"])
INDEX = ["basin", "soil", "unit", "mode", "kcb"]


def save(frames, name, extra, out):
    pd.concat(frames, names=[*INDEX, extra]).to_csv(
        out / f"{name}.csv", float_format="%.10g"
    )


def verify(home, old, level):
    def parts(folder):
        rows = (folder / "runs/pmetpara.txt").read_text().splitlines()
        assert len(rows) == 1 + int(rows[0])
        return [s.split(",") for s in rows[1:]]

    for before, after in zip(parts(old), parts(home), strict=True):
        assert (
            after[0] == before[0]
            and after[2:] == before[2:]
            and float(after[1]) == level / 100
        )
    for source in (old / "runs").iterdir():
        if source.name != "pmetpara.txt":
            assert (home / "runs" / source.name).samefile(source)


def balances(file, basin):
    with file.open("rb") as f:
        # Event diagnostics following the audit vary in length by hill.
        pos = f.seek(0, 2)
        text = ""
        while pos and "balance=surface" not in text:
            pos = max(0, pos - 8192)
            f.seek(pos)
            text = f.read(8192).decode(errors="replace") + text
    records = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        text,
    )
    assert {r[0] for r in records} == {"surface", "soil", "link", "lateral", "hill"}, (
        file
    )
    for _, count, _, peak, bound in records:
        assert int(count) == (8766 if basin == "cedar" else 16802)
        assert abs(float(peak)) <= float(bound)
    return {
        "max_peak_m3": max(abs(float(r[3])) for r in records),
        "max_drift_m3": max(abs(float(r[2])) for r in records),
    }


def peaks(daily, control, basin):
    results = []
    for pool, selection in CENTERS[CENTERS.basin == basin].groupby("pool"):

        def windows(x, selection=selection):
            return np.stack(
                [
                    x.delivery.loc[d - pd.Timedelta(days=3) : d + pd.Timedelta(days=3)]
                    for d in selection.date
                ]
            )

        a = windows(control)
        b = windows(daily)
        delta = (b - a).sum(axis=1)
        shift = b.argmax(axis=1) - a.argmax(axis=1)
        results.append(
            {
                "pool": pool,
                "n": len(delta),
                "mean7": b.sum(axis=1).mean(),
                "mean_delta": delta.mean(),
                "min_delta": delta.min(),
                "max_delta": delta.max(),
                "largest_change": selection.iloc[np.abs(delta).argmax()].date.date()
                if delta.any()
                else "",
                "changed": int((shift != 0).sum()),
                "earlier": int((shift < 0).sum()),
                "later": int((shift > 0).sum()),
            }
        )
    return pd.DataFrame(results).set_index("pool")


def series(x, b):
    # Show actual daily fields for the 1994 dry-down and October recharge.
    if b == "cedar":
        return x.loc[
            "1994-06-30":"1994-11-30",
            ["deep", "deep_uptake", "uptake", "et", "liquid", "delivery"],
        ].rename_axis("date")
    return x.loc[
        "1996-12-24":"1997-01-10",
        ["deep", "deep_uptake", "uptake", "et", "liquid", "delivery"],
    ].rename_axis("date")


def main(work, out):
    archives = pd.read_csv(ROOTS / "audit.csv")
    yr, ev, day, peak = {}, {}, {}, {}
    audit = []
    summary = []
    for b, soil, m, level, ids in cases():
        base = LEVELS[b][0]
        key = f"{m}-{soil}-{level}"
        home = work / b / key
        verify(home, work / b / f"{m}-{soil}-{base}", level)
        if level == base:
            refs = {}
        units = {}
        if soil == "source":
            data, meta = panel(work, b, key)
            units["panel"] = data
        else:
            meta = pd.read_csv(home / "1.csv")
        if b == "cedar":
            units["hill1"] = pd.read_parquet(home / "1.parquet")
        old = archives[
            (archives.basin == b)
            & (archives.case == f"{m}-{soil}")
            & archives.hill.isin(ids)
        ]
        assert meta.hill.nunique() == len(ids)
        on = ["hill", "ofe"]
        np.testing.assert_array_equal(meta[on], old[on])
        np.testing.assert_allclose(
            meta[["rdmax_min", "rdmax_max", "root_min", "root_max"]],
            old[["rdmax_min", "rdmax_max", "root_min", "root_max"]],
        )
        if level == base:
            np.testing.assert_array_equal(meta.pass_sha256, old.pass_sha256)
        for h, group in meta.groupby("hill"):
            path = home / f"hills/{h}/H{h}.hbp"
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert group.pass_sha256.eq(digest).all()
            audit.append(
                {
                    "basin": b,
                    "soil": soil,
                    "mode": m,
                    "kcb": level / 100,
                    "hill": h,
                    **(balances(home / f"{h}.err", b) if m == "D" else {}),
                    "ofes": len(group),
                    "pass_sha256": digest,
                    "stock_gap_mm": group.stock_gap_mm.max(),
                    "draw_gap_mm": group.draw_gap_mm.max(),
                }
            )
        for unit, x in units.items():
            if level == base:
                refs[unit] = x
            control = refs[unit]
            idx = (b, soil, unit, m, level / 100)
            last = 2002 if b == "cedar" else 2025
            y = years(x, last)
            yr[idx] = y
            ev[idx] = events(x, b)
            day[idx] = series(x, b)
            if unit == "panel":
                peak[idx] = peaks(x, control, b)
            window = x.loc["1982" : str(last)]
            summer = window[window.index.month.isin([7, 8, 9])]
            focus = summer[summer.index.year == 1994]
            fall = window[window.index.month.isin([10, 11])]
            monthly = summer.groupby(summer.index.month).uptake.mean()
            delta = x.delivery - control.delivery
            row = dict(zip(INDEX, idx, strict=True))
            row.update(y.mean().to_dict())
            row.update(
                jas_rate=summer.uptake.mean(),
                jul_rate=monthly[7],
                aug_rate=monthly[8],
                sep_rate=monthly[9],
                days_above_5_per_summer=(summer.uptake > 5).sum() / len(y),
                fall_delivery=fall.delivery.sum() / len(y),
                jas94=focus.uptake.sum(),
                deep94=focus.deep_uptake.sum(),
                et94=focus.et.sum(),
                rate94=focus.uptake.mean(),
                peak94=focus.uptake.max(),
                above5_94=int((focus.uptake > 5).sum()),
                demand94=focus.demand.sum(),
                max_delivery_date=delta.abs().idxmax().date() if delta.any() else "",
                max_delivery_delta=delta.loc[delta.abs().idxmax()],
                max_swe_delta=(x.swe - control.swe).abs().max(),
                max_liquid_delta=(x.liquid - control.liquid).abs().max(),
                # Remaining stores include surface, interception and groundwater.
                residual=y.annual_liquid.mean()
                - y.annual_et.mean()
                - y.annual_delivery.mean()
                - (x.storage.loc[f"{last}-12-31"] - x.storage.loc["1981-12-31"])
                / len(y),
            )
            summary.append(row)
    for table, name, field in [
        (yr, "years", "year"),
        (ev, "events", "start"),
        (peak, "peaks", "pool"),
        (day, "daily", "date"),
    ]:
        save(table, name, field, out)
    pd.DataFrame(summary).to_csv(
        out / "response.csv", index=False, float_format="%.10g"
    )
    pd.DataFrame(audit).to_csv(out / "audit.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
