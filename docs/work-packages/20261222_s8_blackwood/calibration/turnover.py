"""Manual S8 audit of gross exchange on HBP 2.2 surface EVENT days.

Use on the already verified S8 captures only. The directory and payload
layouts follow src/continuous/hbp.rs Writer::append and Writer::finish.
"""

import argparse
import csv
import datetime as dt
import struct
import zlib
from pathlib import Path

import numpy as np

CASES = ("p120_t15", "p120_t15_k65", "p100_t0_k65", "p120_t0", "p100_t0")
YEARS = 46
SLOTS = 366
FIRST = 1980
YEAR_BLOCK = struct.Struct("<IIHHQIIBII")
DAY_INDEX = np.dtype(
    [
        ("year", "<u4"),
        ("calendar", "<i4"),
        ("slot", "<u2"),
        ("kind", "u1"),
        ("group", "<u4"),
        ("index", "<u2"),
        ("offset", "<u4"),
        ("size", "<u4"),
        ("crc", "<u4"),
    ]
)
# Daily header, duration, tcs, alpha and unit runoff precede surface volume.
VOLUME = struct.calcsize("<IiHBHHdddq")
# Then surface, four lateral and tile quantities, and peak precede detachment.
DETACH = VOLUME + struct.calcsize("<5qd")
DEPOSIT = DETACH + struct.calcsize("<q")
COLUMNS = [
    "case",
    "hill",
    "changed_event_days",
    "max_change_date",
    "old_det_kg",
    "old_dep_kg",
    "new_det_kg",
    "new_dep_kg",
    "old_events_det_kg",
    "old_events_dep_kg",
    "new_events_det_kg",
    "new_events_dep_kg",
]


def events(data):
    assert data.startswith(b"WFPHBP01\x02\0\x02\0\x01")
    start = data.index(struct.pack("<IIiH", YEARS * SLOTS, 1, FIRST, 1))
    index = np.frombuffer(data, DAY_INDEX, YEARS * SLOTS, start + 4).reshape(
        YEARS, SLOTS
    )
    table = start + 4 + index.nbytes
    assert struct.unpack_from("<I", data, table)[0] == YEARS
    values = np.zeros((YEARS, SLOTS, 3))
    for i, block in enumerate(index):
        fields = YEAR_BLOCK.unpack_from(data, table + 4 + i * YEAR_BLOCK.size)
        n, year, count, days, pos, size, raw, codec, _, _ = fields
        assert (n, year, count, days, codec) == (i, i + 1, SLOTS, SLOTS, 1)
        decoded = zlib.decompress(memoryview(data)[pos : pos + size])
        assert len(decoded) == raw
        assert np.all(block["calendar"] == FIRST + i)
        assert np.array_equal(block["slot"], np.arange(1, SLOTS + 1))
        active = block["kind"] == 2
        offsets = block["offset"][active].astype("i8")
        buf = np.frombuffer(decoded, dtype="u1")
        for col, delta in enumerate([VOLUME, DETACH, DEPOSIT]):
            integers = buf[offsets[:, None] + delta + np.arange(8)].view("<i8")[:, 0]
            values[i, active, col] = integers * 1e-9
    return values


def compare(root, case, stiff=False):
    old = root.parent if case == "p100_t0" else root / "rust" / case
    new = root / "integration" / case
    if stiff:
        old, new = new, root / "final" / case
    for hill in range(1, 602):
        if stiff and hill == 45 and case in ("p110_t15", "p100_t15"):
            assert not (old / "output/H45.hbp").exists()
            continue
        name = f"output/H{hill}.hbp"
        before, after = (base / name for base in (old, new))
        a, b = before.read_bytes(), after.read_bytes()
        if a == b:
            continue
        x, y = events(a), events(b)
        assert np.array_equal(x[:, :, 0], y[:, :, 0]), (case, hill)
        change = abs(y[:, :, 1:] - x[:, :, 1:]).max(axis=2)
        changed = int(np.count_nonzero(change))
        if not changed:
            continue
        i, j = np.unravel_index(change.argmax(), change.shape)
        date = dt.date(FIRST + int(i), 1, 1) + dt.timedelta(days=int(j))
        yield [
            case,
            hill,
            changed,
            date,
            *x[i, j, 1:],
            *y[i, j, 1:],
            *x.sum(axis=(0, 1))[1:],
            *y.sum(axis=(0, 1))[1:],
        ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    from score import GRID

    parser.add_argument("--cases", nargs="+", choices=GRID)
    parser.add_argument(
        "--stiff",
        action="store_true",
        help="Compare e8f69f07 with 260dc20c on common passes",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    with args.destination.open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        for key in args.cases or (GRID if args.stiff else CASES):
            assert args.stiff or key in CASES
            writer.writerows(compare(args.capture.resolve(), key, args.stiff))
            print(key, "verified", flush=True)
