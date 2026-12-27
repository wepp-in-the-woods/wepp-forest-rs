"""Compare matched basin samples. Retain pass provenance and mass checks."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from histories import ARMS, HERE, LEVEL

sys.path.insert(0, str(HERE.parent / "kcb"))
from compare import balances, peaks
from summary import events, panel, years


def main(prior, work, out):
    refs = pd.read_csv(HERE.parent / "kcb/audit.csv")
    daily, annual, storms, windows = {}, {}, {}, {}
    checks = []
    rows = []
    for b, k in LEVEL.items():
        last = 2002 if b == "cedar" else 2025
        for m in "DS":
            for arm in ["control", *ARMS]:
                base = arm == "control"
                key = m if base else f"{m}-{arm}"
                home = work / b / key
                src = prior / b / f"{m}-source-{k}"
                for name in ["runs", "study-arm", "inflow"]:
                    assert (home / name).samefile(src / name)
                if base:
                    x, meta = panel(prior, b, src.name)
                    ref = x
                    original = meta.copy()
                else:
                    assert (home / "trial").read_text().strip() == arm
                    x, meta = panel(work, b, key)
                    np.testing.assert_array_equal(
                        meta[["hill", "ofe", "area_m2", "root_min", "root_max"]],
                        original[["hill", "ofe", "area_m2", "root_min", "root_max"]],
                    )
                for h, group in meta.groupby("hill"):
                    digest = hashlib.sha256(
                        (home / f"hills/{h}/H{h}.hbp").read_bytes()
                    ).hexdigest()
                    assert group.pass_sha256.eq(digest).all()
                    if base:
                        expected = refs.query(
                            "basin==@b and mode==@m and soil=='source' and hill==@h and kcb==@k/100"
                        )
                        assert expected.pass_sha256.item() == digest
                    checks.append(
                        dict(
                            basin=b,
                            mode=m,
                            arm=arm,
                            hill=h,
                            ofes=len(group),
                            sha256=digest,
                            **(balances(home / f"{h}.err", b) if m == "D" else {}),
                            stock_mm=group.stock_gap_mm.max(),
                            draw_mm=group.draw_gap_mm.max(),
                        )
                    )
                ix = (b, m, arm)
                y = years(x, last)
                annual[ix] = y
                storms[ix] = events(x, b)
                windows[ix] = peaks(x, ref, b)
                delta = x.delivery - ref.delivery
                days = x.loc["1982" : str(last)]
                change = (days.storage.iloc[-1] - x.storage.loc["1981-12-31"]) / len(y)
                mean = y.mean()
                rows.append(
                    dict(
                        basin=b,
                        mode=m,
                        arm=arm,
                        kcb=k / 100,
                        **mean.to_dict(),
                        max_date=delta.abs().idxmax().date() if delta.any() else "",
                        max_daily=delta.loc[delta.abs().idxmax()],
                        max_swe=abs(x.swe - ref.swe).max(),
                        max_liquid=abs(x.liquid - ref.liquid).max(),
                        storage_change=change,
                        residual=mean.annual_liquid
                        - mean.annual_et
                        - mean.annual_delivery
                        - change,
                    )
                )
                dates = (
                    pd.date_range("1994-10-23", "1994-10-30").union(
                        pd.date_range("1999-11-22", "1999-11-28")
                    )
                    if b == "cedar"
                    else pd.date_range("1996-12-29", "1997-01-04")
                )
                daily[ix] = x.loc[
                    dates,
                    [
                        "liquid",
                        "storage",
                        "deep",
                        "swe",
                        "et",
                        "seepage",
                        "surface",
                        "lateral",
                        "base",
                        "delivery",
                    ],
                ]
    assert len(checks) == 900
    for frames, name, col in [
        (annual, "years", "year"),
        (storms, "events", "start"),
        (daily, "daily", "date"),
        (windows, "windows", "pool"),
    ]:
        pd.concat(frames, names=["basin", "mode", "arm", col]).to_csv(
            out / f"{name}.csv", float_format="%.10g"
        )
    for records, name in [(checks, "passes"), (rows, "budgets")]:
        pd.DataFrame(records).to_csv(
            out / f"{name}.csv", index=False, float_format="%.10g"
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
