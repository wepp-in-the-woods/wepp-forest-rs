"""Reframe pinned interval shards independently of the production codecs."""
import hashlib
import sys
import tomllib
from pathlib import Path
from struct import pack, pack_into, unpack_from


def crc_entry(c):
    for _ in range(8):
        c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)
    return c


TABLE = tuple(map(crc_entry, range(256)))


def crc(data):
    c = 0xFFFFFFFF
    for byte in data:
        c = (c >> 8) ^ TABLE[(c ^ byte) & 255]
    return c ^ 0xFFFFFFFF


def string(s):
    b = s.encode()
    return pack("<I", len(b)) + b


def encode(panel):
    data = pack("<I", len(panel))
    for item in sorted(panel, key=lambda row: row["id"]):
        data += string(item["id"]) + string(item["name"])
        data += pack("<4d", *(item[k] for k in (
            "surface_mg_l", "lateral_mg_l", "baseflow_mg_l", "sediment_mg_kg")))
    return data


def frame(source, panel):
    def u32(i):
        return unpack_from("<I", source, i)[0]

    assert source[:12] == b"WFPHBP01\x02\0\x02\0"
    assert u32(-20) == crc(source[:-20] + bytes(4) + source[-16:])
    head = u32(13)
    years = u32(head + 4)
    assert years == u32(-12)
    old = string("wepp-forest-rs/interval-v1")
    assert source[50:].startswith(old)
    tag = string("wepp-forest-rs/interval-pollutants-v1")
    climate = head + 18 + len(string("wepp-gregorian-v1")) + 3
    slots = climate + 4 + u32(climate) + 8 + 4 + 5 * 8
    assert source[slots:slots + 32] == bytes(32)
    table = source.index(pack("<IIIHH", years, 0, 1, 366, 366), slots + 32)
    start = table + 4 + years * 37
    assert crc(source[table:start]) == u32(-24)
    data = bytearray(source)
    data[slots:slots + 32] = encode(panel)
    data[50:50 + len(old)] = tag
    head += len(tag) - len(old)
    data[10] = 3
    pack_into("<I", data, 13, head)
    pack_into("<I", data, head - 4, crc(data[:head - 4] + bytes(4)))
    delta = len(data) - len(source)
    for year in range(years):
        pos = table + 4 + year * 37 + 12
        offset, = unpack_from("<Q", source, pos)
        pack_into("<Q", data, pos + delta, offset + delta)
    pack_into("<I", data, -24, crc(data[table + delta:start + delta]))
    pack_into("<I", data, -20, 0)
    pack_into("<I", data, -20, crc(data))
    assert source[start:-28] == data[start + delta:-28]
    return data


def generate(root, manifest):
    panel = tomllib.loads(Path("examples/run-files/pollutants.toml").read_text())["constituent"]
    for line in manifest.read_text().splitlines() + ["- dry/H1.hbp"]:
        digest, name = line.split()
        data = (root / name).read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        assert digest in (actual, "-")
        if data[10] != 2:
            continue
        print(actual, "", name)
        cases = {"pair": panel}
        if name == "groundwater/H1.hbp":
            cases.update(single=panel[:1], changed=[dict(panel[0], surface_mg_l=1.), panel[1]],
                         hundred=[dict(panel[0], id=f"C{i:03}") for i in range(100)])
        for label, entries in cases.items():
            path = root / label / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(frame(data, entries))
            print(hashlib.sha256(path.read_bytes()).hexdigest(), "", path.relative_to(root))


if __name__ == "__main__":
    generate(*map(Path, sys.argv[1:]))
