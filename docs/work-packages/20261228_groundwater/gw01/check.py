"""Check first admission, gauge overlay, sediment storage and historical identity."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from prepare import SED, roots, sha

sys.path.insert(0, str(SED))
from baseline import audit

SHARES = {"local": 1.0, "half": 0.5, "held": 0.0, "zero": 0.0}


def table(case, name):
    return case / "out/interchange" / (name + ".parquet")


def identical(case, prior):
    assert (
        (prior / "out/sediment_budget.csv")
        .read_bytes()
        .startswith((case / "out/sediment_budget.csv").read_bytes())
    )
    for name in (
        "chanwb",
        "chan.out",
        "ebe_pw0",
        "sediment.channel.daily",
        "chnwb",
        "loss_pw0.all_years.class_data",
    ):
        a, b = [table(folder, name) for folder in [case, prior]]
        if sha(a) == sha(b):
            continue
        # Different Parquet boundaries and shortened calendars can change container bytes.
        old = pq.ParquetFile(b).iter_batches(batch_size=8192)
        for batch in pq.ParquetFile(a).iter_batches(batch_size=8192):
            assert batch.equals(next(old).slice(0, len(batch))), (case, name)


def verify(case, ref, key, span, mode):
    n, last, end = (
        (371, 1235, "2003-12-31")
        if key == "Map"
        else (315, 916, "1992-12-31" if span == "pilot" else "2025-12-31")
    )
    g, rec = audit(case, case.name, n, last, end, sha(table(case, "chanwb")))
    p = pd.read_parquet(table(case, "chan.out"))
    x = pd.read_csv(case / "exchange.csv", engine="pyarrow")
    assert len(x) == len(g)
    np.testing.assert_array_equal(x.year, g.index.year)
    np.testing.assert_array_equal(x.day, g.index.day_of_year)
    x.index = g.index
    np.testing.assert_array_equal(x.volume_m3, g.volume_m3)
    np.testing.assert_allclose(x.peak_m3_s, p["Peak_Discharge (m^3/s)"], rtol=1.0e-7)
    base = ref["base_m3"] if ref is not None else x.base_m3
    np.testing.assert_array_equal(x.base_m3, base * SHARES[mode])
    cols = ["year", "julian", "wepp_id", "Base (mm)", "Area (m^2)"]
    first = pd.read_parquet(table(case, "chnwb"), columns=cols)
    assert len(first) == len(x) * n
    np.testing.assert_array_equal(first.year, x.index.year.repeat(n))
    np.testing.assert_array_equal(first.julian, x.index.day_of_year.repeat(n))
    np.testing.assert_array_equal(first.wepp_id, np.tile(np.arange(1, n + 1), len(x)))
    admitted = first["Base (mm)"].to_numpy()
    if ref is not None:
        direct = pd.read_parquet(
            table(case.parent / f"{span}-{key}-local", "chnwb"), columns=["Base (mm)"]
        )
        np.testing.assert_array_equal(admitted, SHARES[mode] * direct["Base (mm)"])
    reach_sum = (
        (admitted * first["Area (m^2)"].to_numpy() / 1000).reshape(-1, n).sum(axis=1)
    )
    np.testing.assert_allclose(x.base_m3, reach_sum, rtol=1e-12)
    rec.update(
        reach_sha256=sha(table(case, "chnwb")), peak_sha256=sha(table(case, "chan.out"))
    )
    x["gain_m3"] = base - x.base_m3
    x["gauge_m3"] = x.volume_m3 + x.gain_m3
    x["gauge_peak_m3_s"] = x.peak_m3_s + x.gain_m3 / 86400.0
    x["change_m3"] = x.stock_m3.diff().fillna(x.stock_m3)
    x["net_m3"] = x.gauge_m3 + x.change_m3 + x.loss_m3 - x.local_m3 - base
    # Shared non-groundwater supply cancels. Check implied supply and reported
    # reach sums separately because MC4 inlets and outlets cross REAL boundaries.
    if ref is not None:
        np.testing.assert_array_equal(g.hills_kg, ref.hills_kg)
        diff = x.net_m3 - ref.net_m3
        rec.update(
            max_daily_water_difference_m3=diff.abs().max(),
            sum_water_difference_m3=diff.sum(),
        )
    rec.update(
        max_daily_residual_m3=x.residual_m3.abs().max(),
        sum_residual_m3=x.residual_m3.sum(),
        exchange_sha256=sha(case / "exchange.csv"),
    )
    x = x.join(g.drop(columns=["year", "day", "volume_m3", "unmet_m3", "residual_kg"]))
    rec.update(
        zip(
            ["wall_s", "user_s", "sys_s", "peak_kib"],
            map(float, (case / "time.csv").read_text().strip().split(",")),
        )
    )
    print(
        case.name,
        "gauge",
        x.gauge_m3.sum(),
        "water",
        rec.get("max_daily_water_difference_m3"),
        rec.get("sum_water_difference_m3"),
        flush=True,
    )
    assert (
        np.isfinite(x.to_numpy()).all()
        and x.stock_m3.min() >= 0
        and x.gain_m3.min() >= 0
    )
    return x, rec


def main(a, b, x, span, key):
    prior = roots(a, b)[key]
    local = x / f"{span}-{key}-local"
    identical(local, prior)
    if span == "pilot":
        identical(local, x / f"{span}-{key}-clean")
    ref = None
    checks = []
    for mode in SHARES:
        case = x / f"{span}-{key}-{mode}"
        data, rec = verify(case, ref, key, span, mode)
        if mode == "local":
            ref = data
        data.to_parquet(case / "checked.parquet")
        checks.append(rec)
    pd.DataFrame(checks).to_csv(
        x / f"{span}-{key}-checks.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]), *sys.argv[4:])
