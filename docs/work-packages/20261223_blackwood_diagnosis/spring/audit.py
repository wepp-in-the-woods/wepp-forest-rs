"""Verify the full runs against the pilot and S8 at the pass and outlet boundaries."""

import argparse
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from extract import DATES, S8
from standard import digest

sys.path.insert(0, str(S8 / "calibration"))
from turnover import DAY_INDEX, DEPOSIT, DETACH, FIRST, SLOTS, YEAR_BLOCK, YEARS


def blocks(path):
    data = path.read_bytes()
    assert data.startswith(b"WFPHBP01\x02\0\x02\0\x01")
    pos = data.index(struct.pack("<IIiH", YEARS * SLOTS, 1, FIRST, 1))
    ix = np.frombuffer(data, DAY_INDEX, YEARS * SLOTS, pos + 4).reshape(YEARS, SLOTS)
    for i, days in enumerate(ix):
        fields = YEAR_BLOCK.unpack_from(data, pos + 8 + ix.nbytes + i * YEAR_BLOCK.size)
        offset, size = fields[4:6]
        raw = zlib.decompress(data[offset : offset + size])
        assert len(raw) == fields[6]
        yield days, raw


def changed(h, old, new):
    for (days, x), (newdays, y) in zip(blocks(old), blocks(new), strict=True):
        for key in days.dtype.names:
            if key != "crc":
                np.testing.assert_array_equal(days[key], newdays[key])
        if x == y:
            continue
        for day in days:
            offset = int(day["offset"])
            end = offset + int(day["size"])
            a, b = x[offset:end], y[offset:end]
            if a == b:
                continue
            # Every other byte including all incoming water and sediment
            # time series, classes and daily state must agree exactly.
            assert (
                day["kind"] == 2
                and a[:DETACH] == b[:DETACH]
                and a[DEPOSIT + 8 :] == b[DEPOSIT + 8 :]
            ), (h, day, [i for i, (l, r) in enumerate(zip(a, b)) if l != r][:20])
            date = pd.Timestamp(int(day["calendar"]), 1, 1) + pd.Timedelta(
                days=int(day["slot"]) - 1
            )
            row = {"hill": h, "date": date.date()}
            for label, pos in [("det", DETACH), ("dep", DEPOSIT)]:
                before, after = (struct.unpack_from("<q", v, pos)[0] for v in [a, b])
                row[label + "_before_kg"] = before * 1e-9
                row[label + "_after_kg"] = after * 1e-9
                row[label + "_delta_kg"] = (after - before) * 1e-9
            yield row


def passes(work, out, mode):
    runs = work / "full" / mode
    df = (
        pd.read_csv(runs / "passes.csv")
        .drop(columns="seconds")
        .set_index("hill")
        .sort_index()
    )
    assert df.index.tolist() == list(range(1, 602))
    base = work.parent / "final/p100_t0"
    manifest = {
        name: sha
        for sha, name in (
            line.split()
            for line in base.with_suffix(".sha256").read_text().splitlines()
        )
    }
    controls = set()
    for name, sha in manifest.items():
        if not name.startswith("runs/"):
            continue
        controls.add(name)
        path = runs / name
        if mode == "standard" and name.endswith(".run.toml"):
            assert (
                base / name
            ).read_bytes() == b"distributed_hydrology = true\n" + path.read_bytes()
        else:
            assert digest(path) == sha
    assert len(controls) == 3015
    for h, r in df.iterrows():
        assert digest(runs / f"runs/p{h}.run.toml") == r.deck_sha256
        assert digest(runs / f"output/H{h}.hbp") == r.hbp_sha256
    assert (runs / "model.sha256").read_text().strip() == digest(work / "full/model")
    if mode == "standard":
        pilot = pd.read_csv(work / "standard/paired.csv").set_index("hill")
        assert (
            len(pilot) == 590
            and (pilot.standard_hbp_sha256 == pilot.release_hbp_sha256).all()
        )
        assert (df.loc[pilot.index].deck_sha256 == pilot.deck_sha256).all()
        df = df.join(pilot.drop(columns="deck_sha256"))
        rows = []
        for h in pilot.index:
            prev = work / f"standard/hills/{h}/H{h}.hbp"
            assert digest(prev) == df.at[h, "release_hbp_sha256"]
            if df.at[h, "hbp_sha256"] != df.at[h, "release_hbp_sha256"]:
                rows.extend(changed(h, prev, runs / f"output/H{h}.hbp"))
        pd.DataFrame(rows).sort_values(["date", "hill"]).to_csv(
            out / "changed.csv", float_format="%.9f", index=False
        )
        print(len(rows), "changed days")
    else:
        archived = {
            int(h): sha
            for h, _, sha in (
                v.split() for v in (base / "status").read_text().splitlines()
            )
        }
        assert df.hbp_sha256.to_dict() == archived
    df.to_csv(out / (mode + "-passes.csv"))


def outlet(work, out, mode):
    reference = work.parent / "final/p100_t0.csv" if mode == "distributed" else None
    return trial_outlet(work, mode, reference)


def trial_outlet(work, mode, reference=None):
    root = work / "full" / mode / "out"
    data = (
        pq.ParquetFile(root / "interchange/ebe_pw0.parquet")
        .read(
            columns=[
                "year",
                "julian",
                "element_id",
                "runoff_volume",
                "peak_runoff",
                "sediment_yield",
            ],
            use_threads=False,
        )
        .to_pandas()
    )
    t = data.loc[data.element_id == 916].reset_index(drop=True)
    assert np.array_equal(t.year, DATES.year) and np.array_equal(
        t.julian, DATES.dayofyear
    )
    b = pd.read_csv(root / "sediment_budget.csv", engine="pyarrow")
    assert np.array_equal(b.year, t.year) and np.array_equal(b.day, t.julian)
    assert np.array_equal(b.outlet_kg, t.sediment_yield)
    assert np.isfinite(b).all().all()
    x = t[["runoff_volume", "peak_runoff", "sediment_yield"]].astype(float)
    assert np.isfinite(x).all().all() and (x >= 0).all().all()
    x.index = DATES
    x.columns = ["volume_m3", "peak_m3_s", "export_kg"]
    if reference is not None:
        prior = pd.read_csv(
            reference,
            engine="pyarrow",
            parse_dates=["date"],
            index_col=0,
        )
        pd.testing.assert_frame_equal(
            x, prior, check_exact=True, check_freq=False, check_names=False
        )
    x.to_csv(work / "full" / (mode + ".csv"), index_label="date")
    return {
        "mode": mode,
        "days": len(x),
        "model_sha256": digest(work / "full/model"),
        "outlet_sha256": digest(work / "full" / (mode + ".csv")),
        "volume_m3": x.volume_m3.sum(),
        "export_kg": x.export_kg.sum(),
        "peak_m3_s": x.peak_m3_s.max(),
        "peak_date": x.peak_m3_s.idxmax().date(),
        "min_volume_minus_peak_halfstep_m3": (x.volume_m3 - 300 * x.peak_m3_s).min(),
        "max_water_residual_m3": b.water_residual_m3.abs().max(),
        "max_sediment_residual_kg": b.residual_kg.abs().max(),
        "max_class_error_kg": b.max_class_error_kg.abs().max(),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    stats = []
    for mode in ["standard", "distributed"]:
        passes(a.work, a.out, mode)
        stats.append(outlet(a.work, a.out, mode))
    pd.DataFrame(stats).to_csv(a.out / "runs.csv", index=False)
