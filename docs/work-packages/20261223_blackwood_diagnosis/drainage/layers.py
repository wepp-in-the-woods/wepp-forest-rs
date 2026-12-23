"""Check all hourly donor totals against the existing calibrated PASS and WAT."""

import hashlib
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from profiles import masks
from study import DATES, HERE, M3_MM, NAMES, ND, write

fields = [
    "tag",
    "year",
    "julian",
    "ofe",
    "area",
    "gradient",
    "length",
    "dz",
    "lateral_k",
    "ks",
    "threshold",
    "ul",
    "close",
    "calls",
    "active",
    "cap",
    "sole",
    "bottom",
    "upper",
]
index = DATES.get_indexer(ND)


def extract(job):
    work, k, h, n, expected = job
    path = work / NAMES[k]
    outputs = path / str(h)
    with (outputs / f"H{h}.hbp").open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == expected
    with (path / f"{h}.log").open("rb") as f:
        a = pd.read_csv(
            io.BytesIO(b"".join(r for r in f if r.startswith(b"LAT,"))), names=fields
        )
    assert len(a) == len(ND) * n and a.calls.eq(24).all()

    def data(file, cols):
        table = pq.ParquetFile(outputs / f"interchange/H.{file}.parquet").read(
            columns=cols, use_threads=False
        )
        return np.column_stack([table[c].to_numpy() for c in cols]).reshape(
            len(DATES), -1, len(cols)
        )[index]

    wat = data("wat", ["year", "julian", "OFE", "latqcc", "Area", "ProfileDepth"])
    toe = data("pass", ["year", "julian", "sbrunv"])[:, 0]
    keys = np.column_stack([ND.year, ND.day_of_year])
    assert np.array_equal(
        wat[:, :, 0:3].reshape(-1, 3), a[["year", "julian", "ofe"]].values
    )
    assert np.array_equal(toe[:, :2], keys) and np.array_equal(wat[:, 0, :2], keys)
    assert (wat[:, :, 2] == np.arange(1, n + 1)).all()
    np.testing.assert_allclose(a.area, wat[:, :, 4].ravel(), rtol=0, atol=0.1)
    area = a.area.to_numpy(dtype=np.float32).reshape(len(ND), n)[:, -1].astype(float)
    # Round-off from hourly subtraction, daily accumulation and f32 outputs.
    total = (a.bottom + a.upper).values.reshape(len(ND), n)
    budget = 32 * np.finfo(np.float32).eps
    np.testing.assert_allclose(total * 1000, wat[:, :, 3], rtol=budget, atol=0)
    np.testing.assert_allclose(total[:, -1] * area, toe[:, 2], rtol=budget, atol=0)
    last = a.iloc[n - 1 :: n]
    assert (
        last[
            ["lateral_k", "ks", "dz", "length", "gradient", "threshold", "ul"]
        ].nunique()
        == 1
    ).all()
    z = last.iloc[0]
    trace = last[["sole", "bottom", "upper"]].values * area[:, None]
    # The isolated bottom-only formula is linear in water over threshold up to capacity.
    coefficient = (
        z.lateral_k
        * 3600
        * z.dz
        * z.gradient
        / np.hypot(1, z.gradient)
        / z.length
        / (z.ul - z.threshold)
    )
    record = {
        "model": k,
        "hill": h,
        "ofes": n,
        "depth_mm": wat[0, -1, 5],
        "slope": z.gradient,
        "length_m": z.length,
        "bottom_k_mm_h": z.lateral_k * 3.6e6,
        "k_ratio": z.lateral_k / z.ks,
        "isolated_fraction": coefficient,
        "calls": a.calls.sum(),
        "active": a.active.sum(),
        "at_cap": a.cap.sum(),
        "max_error_mm": np.max(np.abs(total * 1000 - wat[:, :, 3])),
        "max_error_m3": np.max(np.abs(trace[:, 1:].sum(axis=1) - toe[:, 2])),
    }
    return record, trace


def main(work, dest):
    days = pd.read_csv(dest / "daily.csv", index_col="date", parse_dates=["date"])
    assert days.index.equals(ND)
    hills = (
        pd.read_csv(dest / "hills.csv")
        .query("model=='D' and period=='peak'")
        .set_index("hill")
    )
    audit = []
    groups = []
    for k, name in NAMES.items():
        ref = pd.read_csv(HERE.parent / f"calibrated/{name}-passes.csv").set_index(
            "hill"
        )
        jobs = [
            (work, k, h, hills.at[h, "ofes"], ref.at[h, "hbp_sha256"])
            for h in hills.index
        ]
        with ProcessPoolExecutor(5) as pool:
            results = list(pool.map(extract, jobs))
        stats = pd.DataFrame([r[0] for r in results])
        stats["ratio"] = hills.ratio.to_numpy()
        series = np.stack([r[1] for r in results])
        summed = series.sum(axis=0)
        np.testing.assert_allclose(
            summed[:, 1:].sum(axis=1),
            days[k + "_lateral"] * M3_MM,
            rtol=32 * np.finfo(np.float32).eps,
        )
        for i, f in enumerate(["sole", "bottom", "upper"]):
            days[k + "_" + f] = summed[:, i] / M3_MM
        for label, dates in masks(days).items():
            totals = series[:, ND.get_indexer(dates)].sum(axis=1)
            if label in ["outside", "peak"]:
                for i, f in enumerate(["sole", "bottom", "upper"]):
                    stats[label + "_" + f + "_m3"] = totals[:, i]
            for group in [0, 1, 25]:
                sel = (stats.ratio == group) if group else np.ones(len(stats), bool)
                sole, bottom, upper = totals[sel].sum(axis=0)
                groups.append(
                    {
                        "model": k,
                        "period": label,
                        "ratio": group,
                        "sole_m3": sole,
                        "bottom_m3": bottom,
                        "upper_m3": upper,
                        "bottom_pct": bottom * 100 / (bottom + upper),
                        "sole_pct": sole * 100 / (bottom + upper),
                    }
                )
        audit.append(stats)
    write(pd.DataFrame(groups), dest, "donors")
    write(pd.concat(audit), dest, "audit")
    write(days.reset_index(), dest, "flows")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
