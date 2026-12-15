"""Read IRS observations and event delivery without manufacturing absent events."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay import design

DATES = pd.date_range("1980-01-01", "2024-12-31")
CALENDAR = np.zeros((46, 13, 32), dtype=int)
CALENDAR[DATES.year - 1979, DATES.month, DATES.day] = (
    DATES.year * 1000 + DATES.dayofyear
)
VALID = set(CALENDAR.ravel()) - {0}


def key(data):
    assert (data[:, 2] == 1).all()
    codes = (data[:, 0] * 1000 + data[:, 1]).astype(int)
    assert set(codes) <= VALID and (np.diff(codes) > 0).all()
    return codes


def event_dates(data):
    d, m, y = data[:, :3].astype(int).T
    codes = CALENDAR[y, m, d]
    assert codes.min() > 0 and (np.diff(codes) > 0).all()
    return codes


def collect(root):
    hill = int(root.parent.name[1:])
    native = np.loadtxt(root / "runs/census.csv", delimiter=",")
    rust = np.loadtxt(root / "rust.csv", delimiter=",")
    e = np.loadtxt(root / f"output/H{hill}.ebe.dat", skiprows=3, usecols=[0, 1, 2, 12])
    report = np.loadtxt(
        root / f"output/H{hill}.element.dat", skiprows=2, usecols=[1, 2, 3, 5, 7, 23]
    )
    for arr in [native, rust, e, report]:
        assert np.isfinite(arr).all() and (arr >= 0).all(), root
    k = key(native)
    on = rust[:, 3] == 1
    assert np.array_equal(key(rust)[on], k), root
    # IRS considers wet days and can exit with zero runoff and zero peak.
    a = native[:, 3:6]
    b = rust[on, 4:7]
    wet = (a[:, :2] > 0).any(axis=1) | (b[:, :2] > 0).any(axis=1)
    frame = pd.DataFrame(
        np.column_stack((a[wet], b[wet])),
        index=k[wet],
        columns=[
            f"{model}_{metric}"
            for model in ["forest", "rust"]
            for metric in ["q", "peak", "ret"]
        ],
    )
    for model in ["forest", "rust"]:
        event = (frame[f"{model}_q"] > 0) | (frame[f"{model}_peak"] > 0)
        frame.loc[~event, [f"{model}_{col}" for col in ("q", "peak", "ret")]] = np.nan
    element = pd.DataFrame(
        report[:, 3:], index=event_dates(report), columns=["runoff", "peak", "sed"]
    )
    ebe = pd.Series(e[:, 3], index=event_dates(e), name="forest_sed")
    delivered = rust[:, 7] == 1
    raw = pd.Series(rust[delivered, 8], index=key(rust)[delivered], name="rust_raw")
    printed = raw.map(lambda v: float(f"{v:.1f}")).rename("rust_sed")
    out = pd.concat([frame, ebe, printed, raw], axis=1).sort_index()
    # Forest SEDOUT format 1100 prints only tenths. Keep the finer
    # ELEMENT values separately to distinguish near-boundary roundoff.
    out["forest_element"] = element.sed
    check = frame.dropna(subset=["forest_q"])
    aligned = element.reindex(check.index)
    assert aligned.notna().all().all(), root
    out["year"] = out.index // 1000
    out["day"] = out.index % 1000
    out["ofe"] = 1
    out["hill"] = hill
    out["scenario"] = root.parents[1].name
    out["case"] = root.name
    audit = [
        len(k),
        (aligned.runoff - check.forest_q * 1000).abs().max(),
        (aligned.peak - check.forest_peak * 3.6e6).abs().max(),
    ]
    return out, audit


if __name__ == "__main__":
    ref, work = [Path(a) for a in sys.argv[1:]]
    cases = design(ref)
    with ProcessPoolExecutor(8) as pool:
        results = list(
            pool.map(collect, [work / "cases" / k for k in cases], chunksize=4)
        )
    frames, audits = zip(*results)
    data = pd.concat(frames, ignore_index=True)
    assert not data.duplicated(["scenario", "hill", "case", "year", "day", "ofe"]).any()
    data.to_parquet(work / "events.parquet", index=False, compression="zstd")
    audit = np.asarray(audits)
    print(
        "Cases, IRS observations, max ELEMENT residuals (mm, mm/h)",
        len(results),
        audit[:, 0].sum(),
        audit[:, 1:].max(axis=0),
    )
    print(data.count())
