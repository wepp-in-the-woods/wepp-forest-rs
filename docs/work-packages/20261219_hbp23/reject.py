"""Exercise semantic checks in both readers on checksum-corrected files."""
from pathlib import Path
from struct import pack_into, unpack_from
import subprocess
import sys
import tempfile
import zlib

from fixtures import crc
from probe import reader, reject


def repair(data):
    end = unpack_from("<I", data, 13)[0]
    pack_into("<I", data, end-4, 0)
    pack_into("<I", data, end-4, crc(data[:end]))
    pack_into("<I", data, -20, 0)
    pack_into("<I", data, -20, crc(data))
    return data


def day_change(data, day, byte, value):
    # These one-year controls have 366 directory rows and one payload block.
    b = bytearray(data)
    table = b.index(b"\x01\0\0\0" + bytes(4) + b"\x01\0\0\0\x6e\x01\x6e\x01")
    start = table + 4 + 37
    directory = table - 4 - 366 * 29
    assert unpack_from("<I", b, directory)[0] == 366
    entry = directory + 4 + (day - 1) * 29
    offset, size = unpack_from("<II", b, entry + 17)
    raw = bytearray(zlib.decompress(b[start:-28]))
    raw[offset + byte] = value
    pack_into("<I", b, entry + 25, crc(raw[offset:offset + size]))
    encoded = zlib.compress(raw)
    b[start:-28] = encoded
    pack_into("<I", b, table+24, len(encoded))
    pack_into("<II", b, table+33, crc(encoded), crc(raw))
    pack_into("<II", b, -28, crc(b[directory:table]), crc(b[table:start]))
    return repair(b)


def check(root, prototype, tmp):
    path = tmp / "H1.hbp"

    def decode():
        return subprocess.run([root / "reference", path, "1"], capture_output=True)

    def both(data, reason):
        path.write_bytes(data)
        result = decode()
        assert result.returncode and reason in result.stderr.decode().lower(), result.stderr
        reject(lambda: reader.hillslope_pass_to_columns(str(path), 1, 2), reason)

    both(prototype.read_bytes(), "regenerate")
    for name in ["dry", "groundwater"]:
        data = (root / "pair" / name / path.name).read_bytes()
        path.write_bytes(data)
        assert decode().returncode == 0
        # Positive readback after recompression verifies the CRC repair itself.
        path.write_bytes(day_change(data, 366, 11, 2))
        assert decode().returncode == 0
        assert len(reader.hillslope_pass_to_columns(str(path), 1, 2)["year"]) == 365
        both(day_change(data, 366, 11, 1), "minor")
        both(day_change(data, 366, 15, 1), "invalid")
        both(day_change(data, 366, 23, 1), "invalid")
        for source, replacement, reason in [
            (b"NO3_N", b"ZZZZZ", "id"),
            (b"interval-pollutants", b"interval-pollutantX", "producer"),
            (b"wepp-gregorian-v1", b"wepp-gregorian-v2", "gregorian"),
        ]:
            both(repair(bytearray(data.replace(source, replacement, 1))), reason)
    print("prototype, bad day minor, padding, IDs, calendar and producer refused")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("qualification requires assertions")
    with tempfile.TemporaryDirectory() as folder:
        check(Path(sys.argv[1]), Path(sys.argv[2]), Path(folder))
