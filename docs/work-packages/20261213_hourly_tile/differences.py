"""List each B2 step with different tile flow on independent histories."""
import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
import struct
import sys


def single(line):
    nums = list(map(float, line.split()))
    fmt = f"{len(nums)}f"
    return struct.unpack(fmt, struct.pack(fmt, *nums))


def compare(writer, native, rust, mode, steps):
    runs = native / "fixed" / mode / "runs"
    with (runs / "fort.88").open() as fi, (runs / "fort.89").open() as fo, \
         (rust / f"{mode}.in").open() as ri, (rust / f"{mode}.out").open() as ro:
        count = 0
        for i, rows in enumerate(zip(fi, fo, ri, ro, strict=True)):
            f, fq, r, rq = map(single, rows)
            assert f[:5] == r[:5]
            count += 1
            if fq[0] == rq[0]:
                continue
            day = date(2014, 1, 1) + timedelta(days=i // steps)
            # Five pipe attributes, then seven fields per layer. Storage
            # is field three. Rust's .out is DRAIN on the Rust inlet,
            # already compared to Rust at single precision by b2_steps.py.
            writer.writerow([mode, 1, day, day.timetuple().tm_yday, i % steps + 1,
                             *(f"{x * 1000:.9f}" for x in (f[35], r[35], f[42], r[42], fq[0], rq[0]))])
        assert count == 1826 * steps


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("rust", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("mode ofe date julian_day step forest_layer5_mm rust_layer5_mm "
                    "forest_layer6_mm rust_layer6_mm forest_tile_mm rust_tile_mm".split())
    for name, steps in (("daily", 1), ("hourly", 24)):
        compare(writer, args.native, args.rust, name, steps)
