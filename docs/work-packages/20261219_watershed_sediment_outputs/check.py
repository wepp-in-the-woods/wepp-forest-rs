"""Read native artifacts and check both sediment contracts on a connected benchmark."""
import argparse
import calendar
import hashlib
import math
import re
import struct
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(parent, candidate, mode, checksum):
    old = parent / "output/interchange"
    new = candidate / "output/interchange"
    hill_name = "sediment_delivery.hill.parquet"
    reach_name = "sediment.channel.daily.parquet"
    assert {p.name for p in new.iterdir()} == {p.name for p in old.iterdir()} | {hill_name, reach_name}
    for path in sorted(old.iterdir()):
        assert digest(path) == digest(new / path.name), path
    assert digest(parent / "stderr") == digest(candidate / "stderr")

    times = pq.read_table(new / hill_name)
    loss = pq.read_table(old / "loss_pw0.all_years.hill.parquet")
    ids = np.asarray(times["wepp_id"])
    years = np.asarray(times["year"])
    year_list = np.unique(years)
    hills = int(ids.max())
    assert np.array_equal(ids, np.tile(np.arange(1, hills+1), len(year_list)))
    assert np.array_equal(years, np.repeat(year_list, hills))
    for actual, expected in [("wepp_id", "wepp_id"), ("year", "year"),
                             ("gross_detachment_kg", "Soil Loss"), ("hillslope_export_kg", "Sediment Yield")]:
        np.testing.assert_array_equal(times[actual], loss[expected])
    kg = np.asarray(times["outlet_delivery_kg"])
    assert np.isfinite(kg).all() and (kg >= 0).all()
    for ratio, den in [("channel_delivery_ratio", "hillslope_export_kg"),
                       ("hillslope_to_outlet_sdr", "gross_detachment_kg")]:
        divisor = np.asarray(times[den])
        live = divisor > 0
        np.testing.assert_array_equal(times[ratio].is_valid(), live)
        np.testing.assert_array_equal(np.asarray(times[ratio])[live], kg[live]/divisor[live])
    if checksum:
        observed = int(re.search(r"delivery checksum (\w+)", checksum.read_text())[1], 16)
        calc = 0
        for year in year_list:
            calc ^= int(year)
            for mass in kg[years == year]:
                calc = (((calc << 7) & ((1 << 64)-1)) | (calc >> 57)) ^ struct.unpack("<Q",struct.pack("<d",mass))[0]
        assert observed == calc

    reach = pq.ParquetFile(new / reach_name)
    for schema, nullable in [(times.schema, {"channel_delivery_ratio","hillslope_to_outlet_sdr"}),
                             (reach.schema_arrow, {"bed_remobilization_kg","bed_storage_end_kg"})]:
        assert schema.metadata[b"schema_version"] == b"1"
        assert {f.name for f in schema if f.nullable} == nullable
        for field in schema:
            if field.name.endswith("_kg"):
                assert field.metadata[b"units"] == b"kg"
    assert reach.schema_arrow.metadata[b"sediment_mode"].decode() == mode
    channels = pq.ParquetFile(old / "loss_pw0.chn.parquet").metadata.num_rows
    days = [(year,j) for year in year_list for j in range(1,366+calendar.isleap(year))]
    expected_year, expected_j = np.asarray(days).T
    assert reach.metadata.num_rows == channels*len(days)

    # Process complete dates in bounded batches so all comparisons use the
    # previous date's actual closing stock, including across row groups.
    offset = 0
    opening = np.zeros(channels)
    outlet = []
    worst = 0.
    for batch in reach.iter_batches(batch_size=channels*max(1,65536//channels)):
        def col(name):
            return np.asarray(batch.column(name))
        r = np.arange(offset, offset+len(batch))
        np.testing.assert_array_equal(col("year"), expected_year[r//channels])
        np.testing.assert_array_equal(col("julian"), expected_j[r//channels])
        np.testing.assert_array_equal(col("wepp_id"), hills+1+r%channels)
        dep = col("bed_deposition_kg")
        exported = col("sediment_export_kg")
        assert np.isfinite(dep).all() and np.isfinite(exported).all()
        assert (dep >= 0).all() and (exported >= 0).all()
        outlet.extend(exported[channels-1::channels])
        if mode == "daily":
            for name in ("bed_remobilization_kg","bed_storage_end_kg"):
                assert batch.column(name).null_count == len(batch)
        else:
            close = col("bed_storage_end_kg").reshape(-1,channels)
            released = col("bed_remobilization_kg").reshape(-1,channels)
            assert np.isfinite(close).all() and (close >= 0).all()
            assert np.isfinite(released).all() and (released >= 0).all()
            prior = np.vstack([opening,close[:-1]])
            left = prior+dep.reshape(-1,channels)
            residual = abs(left-released-close)
            worst = max(worst, residual.max())
            # Five classes, 144 intervals, two updates, and day-end sums.
            assert (residual <= np.maximum(5*144*2*8*np.finfo(float).eps*left, 5*144*2*8*np.nextafter(0.,1.))).all()
            opening = close[-1]
        offset += len(batch)
    assert offset == reach.metadata.num_rows
    ebe = pq.read_table(old / "ebe_pw0.parquet",columns=["element_id","sediment_yield"])
    np.testing.assert_array_equal(outlet, np.asarray(ebe["sediment_yield"])[np.asarray(ebe["element_id"])==hills+channels])
    assert sum(kg) <= math.fsum(outlet) * (1 + 1e-8)
    supplied = math.fsum(np.asarray(times["hillslope_export_kg"]))
    delivered = math.fsum(kg)
    closure = None
    if mode != "daily":
        terminal = re.compile(r"bed_hill_kg=(\S+) bed_channel_kg=\S+ suspended_hill_kg=(\S+)")
        with (candidate / "stderr").open() as log:
            remaining = math.fsum(float(v) for line in log if (m := terminal.search(line)) for v in m.groups())
        closure = supplied - delivered - remaining
        # LOSS multiplies stored daily concentrations by rounded runoff. HBP
        # interval kg use the underlying class masses, with REAL conversions.
        assert abs(closure) <= supplied * 1e-6, (supplied,delivered,remaining,closure)
    print(f"{candidate.name}: {len(times)} hill-years, {offset} channel-days, "
          f"hill supply {supplied:.9g} kg, delivered {delivered:.9g} kg, "
          f"outlet {math.fsum(outlet):.9g} kg, max bed residual {worst:.6g} kg, "
          f"network hill residual {closure} kg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("mode",choices=("daily","hourly","runoff"))
    parser.add_argument("--checksum-stderr",type=Path)
    args = parser.parse_args()
    verify(args.parent,args.candidate,args.mode,args.checksum_stderr)
