"""Copy complete 1980–92 HBP 2.2 blocks and regenerate only the indexes and footer."""

import csv
import hashlib
import struct
import sys
from pathlib import Path

from google_crc32c import value as crc

HERE = Path(__file__).resolve().parent
PASSES = HERE.parents[1] / "20261227_subsurface_hydrology/d7a/passes.csv"
BLOCK = struct.Struct("<IIHHQIIBII")
YEARS = 13


def prefix(raw, hill):
    assert raw.startswith(b"WFPHBP01\x02\0\x02\0\x01")
    start = struct.unpack_from("<I", raw, 13)[0]
    assert struct.unpack_from("<IIi", raw, start) == (hill, 46, 1980)
    calendar = raw.index(struct.pack("<IIiHHHB", 46, 1, 1980, 366, 1, 366, 0))
    days = raw.index(struct.pack("<IIiH", 46 * 366, 1, 1980, 1))
    table = days + 4 + 46 * 366 * 29
    assert struct.unpack_from("<I", raw, table)[0] == 46
    out = bytearray(raw[:calendar])
    struct.pack_into("<I", out, start + 4, YEARS)
    out += struct.pack("<I", YEARS) + raw[calendar + 4 : calendar + 4 + YEARS * 15]
    out += raw[calendar + 4 + 46 * 15 : days]
    directory = (
        struct.pack("<I", YEARS * 366) + raw[days + 4 : days + 4 + YEARS * 366 * 29]
    )
    out += directory
    index = bytearray(struct.pack("<I", YEARS))
    payload = bytearray()
    offset = len(out) + 4 + BLOCK.size * YEARS
    for year in range(YEARS):
        rec = list(BLOCK.unpack_from(raw, table + 4 + year * BLOCK.size))
        begin, size = rec[4:6]
        block = raw[begin : begin + size]
        assert rec[0] == year and crc(block) == rec[-2]
        rec[4] = offset + len(payload)
        index += BLOCK.pack(*rec)
        payload += block
    out += index + payload
    out += (
        struct.pack("<IIIII", crc(directory), crc(bytes(index)), 0, 366 * YEARS, YEARS)
        + b"ENDHBP01"
    )
    struct.pack_into("<I", out, len(out) - 20, crc(bytes(out)))
    return out


def main(case, dest):
    dest.mkdir()
    with PASSES.open() as f:
        checks = {
            int(r["hill"]): r["pass_sha256"]
            for r in csv.DictReader(f)
            if r["model"] == "D10"
        }
    for hill in range(1, 602):
        name = f"H{hill}.hbp"
        raw = (case / "output" / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == checks[hill]
        (dest / name).write_bytes(prefix(raw, hill))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
