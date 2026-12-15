"""Daily exchange and REAL transfer residuals from the private observer."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(sys.argv[1])
d = pd.read_csv(work / "inputs.csv", index_col="date", parse_dates=["date"])
summaries, traces = [], []
for trial in ["k1_s19", *(work / "daily_selection.txt").read_text().splitlines()]:
    root = work / "observer" / trial
    b = pd.read_csv(
        root / "budget",
        float_precision="round_trip",
        names=["year", "j", "det", "dep", "transfer", "export", "depth_ft"],
    )
    np.testing.assert_array_equal(b.year, d.index.year)
    np.testing.assert_array_equal(b.j, d.index.dayofyear)
    assert np.isfinite(b.values).all() and (b.depth_ft > 0).all()
    assert (b[["det", "dep", "export"]] >= 0).all().all()
    b.index = d.index
    raw = pd.read_csv(
        work / "daily" / trial / "routed/water_events.csv", float_precision="round_trip"
    )
    np.testing.assert_array_equal(b.export, raw.outlet_sediment_kg)
    b["residual"] = d.hills_kg + b.det - b.dep - b.export
    b["corrected"] = b.residual + b.transfer
    for period, group in [
        ("full", b),
        ("fit", b.loc["1982":"1985"]),
        ("test", b.loc["1986":"1992-09-29"]),
    ]:
        i = group.residual.abs().idxmax()
        j = group.corrected.abs().idxmax()
        summaries.append(
            {
                "trial": trial,
                "period": period,
                "hills_kg": d.hills_kg[group.index].sum(),
                "detached_kg": group.det.sum(),
                "deposited_kg": group.dep.sum(),
                "export_kg": group.export.sum(),
                "min_depth_ft": group.depth_ft.min(),
                "residual_kg": group.residual.sum(),
                "transfer_kg": group.transfer.sum(),
                "remaining_kg": group.corrected.sum(),
                "max_date": i.date(),
                "max_residual_kg": group.residual[i],
                "export_on_max_kg": group.export[i],
                "adjusted_max_date": j.date(),
                "adjusted_residual_kg": group.corrected[j],
            }
        )
    sample = pd.read_csv(
        root / "sample",
        float_precision="round_trip",
        names=[
            "element",
            "length_m",
            "slope",
            "lateral_m3",
            "base_m3",
            "local_m3",
            "volume_m3",
            "peak_m3_s",
            "inlet_kg",
            "detached_kg",
            "deposited_kg",
            "export_kg",
            "min_opening_ft",
            "max_shear_psf",
            "max_eroding_width_ft",
        ],
    )
    sample.sort_values("element", inplace=True)
    np.testing.assert_array_equal(sample.element, np.arange(587, 893))
    assert np.isfinite(sample.values).all()
    np.testing.assert_allclose(sample.detached_kg.sum(), b.loc["1987-05-01", "det"], rtol=1e-13)
    sample["rank_det"] = sample.detached_kg.rank(method="min", ascending=False).astype(int)
    sample.insert(0, "trial", trial)
    traces.append(sample)
    print(
        trial,
        "reaches detaching",
        (sample.detached_kg > 0).sum(),
        "sum kg",
        sample.detached_kg.sum(),
        "lateral",
        sample.lateral_m3.sum(),
        "base",
        sample.base_m3.sum(),
        "local",
        sample.local_m3.sum(),
    )
    print(sample.nlargest(2, "detached_kg")[["element", "detached_kg", "max_shear_psf", "slope"]])
for name, frame in [("network", pd.DataFrame(summaries)), ("may1", pd.concat(traces))]:
    frame.to_csv(work / "report" / f"{name}.csv", index=False, float_format="%.12g")
