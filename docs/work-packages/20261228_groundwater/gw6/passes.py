"""Verify all 1,000 matched hill pairs without inferring recharge from withdrawals."""

import hashlib
import struct
import sys
import zlib
from pathlib import Path

import pyarrow.parquet as pq

root = Path(sys.argv[1])


def payloads(path, i, version):
    data = path.read_bytes()
    get = struct.unpack_from
    assert get("<HH", data, 8) == version
    end = get("<I", data, 13)[0]
    assert get("<IIi", data, end) == (i, 3, 1)
    n = 3 * 366
    directory = data.index(struct.pack("<IIiH", n, 1, 1, 1), end)
    table = directory + 4 + 29 * n
    for year in range(3):
        start, size = get("<QI", data, table + 4 + 37 * year + 12)
        raw = zlib.decompress(data[start : start + size])
        for j in range(366):
            offset, length = get(
                "<II", data, directory + 4 + 29 * (year * 366 + j) + 17
            )
            p = raw[offset : offset + length]
            assert get("<IiH", p) == (year + 1, year + 1, j + 1)
            kind = p[10]
            stop = 15 + [0, 32, 40 + 32 + 24 + 2 * 44 + 2 * 196 + 4 + 144 * 48][kind]
            yield p[:11], p[15:stop], get("<d", p, stop)[0] if version[0] == 3 else None


events = 0
sha = hashlib.sha256()
for i in range(1, 1001):
    old = root / "paired" / f"H{i}.hbp"
    new = root / "output" / f"H{i}.hbp"
    debit = pq.read_table(
        root / "output/interchange" / f"H{i}.recharge.parquet",
        columns=["bottom_drainage_m3"],
    )[0].to_pylist()
    assert len(debit) == 1095 and sum(debit) > 0
    n = 0
    for a, b in zip(payloads(old, i, (2, 2)), payloads(new, i, (3, 0)), strict=True):
        assert a[:2] == b[:2], (i, a[0])
        sha.update(b[0])
        sha.update(b[1])
        if struct.unpack_from("<H", b[0], 8)[0] == 366:
            assert b[2] == 0 and b[0][10] == 0
        else:
            assert b[2] == debit[n]
            events += b[0][10] == 2
            n += 1
    assert n == 1095
print("events", events, "shared payload SHA-256", sha.hexdigest())
