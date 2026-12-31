"""Round-trip the two-year Blackwood 61 records through the unchanged D5 reader."""

import csv
import ctypes
import io
import math
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

import numpy as np
import pandas as pd
from build import ARCHIVE
from replay import ARC, case, digest

w = Path(sys.argv[1]).resolve()
rust = (ARC / "candidate/model/src/continuous/hbp.rs").read_text()
code = rust[rust.index("fn crc(") : rust.index("// Reproduce the pass reader")]
(w / "crc.rs").write_text(
    code
    + """
#[no_mangle]
pub unsafe extern "C" fn check(data:*const u8,n:usize)->u32{
    crc(std::slice::from_raw_parts(data,n))
}
"""
)
subprocess.run(
    ["rustc", "-O", "--crate-type=cdylib", w / "crc.rs", "-o", w / "libcrc.so"],
    check=True,
)
func = ctypes.CDLL(str(w / "libcrc.so")).check
func.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
func.restype = ctypes.c_uint32


def crc(b):
    return func((ctypes.c_char * len(b)).from_buffer(b), len(b))


def check(path, expected):
    r = subprocess.run([ARCHIVE / "hours", path], capture_output=True, check=False)
    if expected:
        assert r.returncode == 0, r.stderr
        return pd.read_csv(io.BytesIO(r.stdout))
    assert r.returncode and b"HbpE015" in r.stderr


def inspect(arm):
    base = case(ARC / "two_year", arm, "blackwood", 61)
    path = base / "hills/61/H61.hbp"
    guard = pd.read_csv(
        Path(__file__).parent.parent / "d6_coupled/guard.csv"
    ).set_index("grid")
    assert digest(path) == guard.at[arm, "hbp"]
    check(path, arm == "equal")
    b = bytearray(path.read_bytes())
    d = b.index(struct.pack("<IIiH", 732, 1, 1980, 1))
    t = d + 4 + 732 * 29
    assert crc(b[d:t]) == struct.unpack_from("<I", b, len(b) - 28)[0]
    total = changed = 0
    examples = []
    for block in range(2):
        start = t + 4 + block * 37
        off, n, size = struct.unpack_from("<QII", b, start + 12)
        raw = bytearray(zlib.decompress(b[off : off + n]))
        assert (
            len(raw) == size and crc(raw) == struct.unpack_from("<I", b, start + 33)[0]
        )
        for j in range(366):
            idx = d + 4 + 29 * (366 * block + j)
            _, year, day, kind, _, _, pos, count, checksum = struct.unpack_from(
                "<IiHBIHIII", b, idx
            )
            if kind != 2:
                continue
            assert crc(raw[pos : pos + count]) == checksum
            assert [
                struct.unpack_from("<I", raw, pos + k)[0] for k in [199, 395, 591]
            ] == [24, 24, 864]
            rows = np.frombuffer(raw, offset=pos + 595, count=864, dtype="<f8").reshape(
                24, 6, 6
            )
            for hour, part in enumerate(rows):
                total += 1
                field = pos + 399 + hour * 8
                value = struct.unpack_from("<d", raw, field)[0]
                summed = math.fsum(part[:, 1:].flat)
                if abs(summed - value) <= 864 * sys.float_info.epsilon * max(
                    summed, value
                ):
                    continue
                assert (
                    0 < value < sys.float_info.min and 0 < summed < sys.float_info.min
                )
                assert sum(map(float, part[:, 1:].flat)) == summed
                examples.append((idx, pos, count, field, summed))
                changed += 1
                yield [
                    arm,
                    year,
                    day,
                    hour + 1,
                    value,
                    summed,
                    (value - summed) / math.ulp(0.0),
                    sum(part[:, 0]),
                ]
    print(arm, total, changed)
    assert changed == int(arm == "flux")
    if arm != "flux":
        return
    idx, pos, count, field, value = examples[0]
    assert n + off == len(b) - 28
    for test, mass in [
        ("derived", value),
        ("zero", 0.0),
        ("adjacent", math.nextafter(value, math.inf)),
    ]:
        struct.pack_into("<d", raw, field, mass)
        struct.pack_into("<I", b, idx + 25, crc(raw[pos : pos + count]))
        payload = bytearray(zlib.compress(raw, 1))
        struct.pack_into("<I", b, start + 20, len(payload))
        struct.pack_into("<II", b, start + 29, crc(payload), crc(raw))
        copy = b[:off] + payload + b[-28:]
        struct.pack_into(
            "<III",
            copy,
            len(copy) - 28,
            crc(copy[d:t]),
            crc(copy[t : t + 4 + 2 * 37]),
            0,
        )
        struct.pack_into("<I", copy, len(copy) - 20, crc(copy))
        dest = w / (test + ".hbp")
        dest.write_bytes(copy)
        df = check(dest, test == "derived")
        if test == "derived":
            ref = pd.read_parquet(base / "daily.parquet")
            x = (
                df.groupby(["year", "julian"])
                .surface_m3.sum()
                .reindex(
                    pd.MultiIndex.from_arrays([ref.index.year, ref.index.day_of_year]),
                    fill_value=0,
                )
            )
            area = guard.at[arm, "area"]
            np.testing.assert_allclose(
                x.values * 1000 / area,
                ref.surface,
                rtol=5 * np.finfo("f").eps,
                atol=24e-6 / area,
            )
            print("checked", len(ref), len(df))


with (w / "precision.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        [
            "arm",
            "year",
            "day",
            "hour",
            "original_kg",
            "regrouped_kg",
            "difference_quanta",
            "water_m3",
        ]
    )
    for arm in ["equal", "flux"]:
        out.writerows(inspect(arm))


def wave():
    # The diagnostic uses 100 stations, four operations per station, eight per class.
    nu = (100 * 4 + 5 * 8) * sys.float_info.epsilon / 2
    quantum = math.ulp(0.0)
    report = []
    for arm in ["equal", "flux"]:
        base = case(ARC / "two_year", arm, "blackwood", 61)
        width = float((base / "runs/p61.slp").read_text().splitlines()[2].split()[1])
        bound = nu / (1 - nu) * sys.float_info.min * max(1.0, width)

        def accepts(a, b, bound=bound):
            return abs(a - b) <= nu / (1 - nu) * (a + b) + bound

        gaps = []
        with (base / "err").open() as log:
            for line in log:
                if line.startswith("SUBNORMAL,"):
                    a, b, limit = map(float, line.split(",")[2:])
                    assert limit == bound and accepts(a, b)
                    assert abs(a - b) > nu / (1 - nu) * (a + b)
                    gaps.append(abs(a - b) / quantum)
        # Probe at the representable boundary and with an ordinary-scale imbalance.
        assert accepts(bound - quantum, 0.0) and accepts(bound, 0.0)
        assert not accepts(bound + quantum, 0.0) and not accepts(1.0, 1.0 + 1e-10)
        report.append(
            {
                "arm": arm,
                "width": width,
                "calls": len(gaps),
                "max_quanta": max(gaps),
                "bound_quanta": bound / quantum,
                "bound_kg": bound,
            }
        )
    pd.DataFrame(report).to_csv(w / "wave.csv", index=False)


wave()
