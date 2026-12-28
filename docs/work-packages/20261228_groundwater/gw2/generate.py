"""GW2 fixture author. Use a fresh destination, never rewrite the frozen corpus."""

import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

import google_crc32c

HERE = Path(__file__).resolve().parent
WIRE = json.loads((HERE / "wire.json").read_bytes())
REG = json.loads((HERE / "registry.json").read_bytes())
PROFILE = WIRE["profile"]
LEGACY = {
    "daily1": (1, 0, "wepp-forest-rs", 0),
    "hourly1": (1, 1, "wepp-forest-rs/hourly-v1", 1),
    "daily2": (2, 0, "wepp-forest-rs", 0),
    "hourly2": (2, 1, "wepp-forest-rs/hourly-v1", 1),
    "src3": (2, 1, "wepp-forest-rs/sources-v1", 1),
    "interval": (2, 2, "wepp-forest-rs/interval-v1", 2),
    "panel": (2, 3, "wepp-forest-rs/interval-pollutants-v1", 2),
    "prototype": (2, 3, "wepp-forest-rs/pollutants-v1", 1),
}
# Only serializer mutations. Structural checksum cases are named separately.
FAULTS = {
    "unknown-major": "header",
    "unknown-minor": "header",
    "role": "header",
    "producer": "header",
    "encoding": "header",
    "schema-digest": "header",
    "registry-digest": "header",
    "dry-last-day": "day_minor",
    "days-v2": "day_minor",
    "legacy-words": "snapshot",
    "state-300": "registry",
    "state-order": "snapshot",
    "registry-name": "registry",
    "shape": "snapshot",
    "reserved": "metadata",
    "panel": "metadata",
    "calendar": "metadata",
    "negative": "recharge",
    "nan": "recharge",
    "infinite": "recharge",
    "pad-flux": "padding",
    "pad-state": "padding",
    "slot": "directory",
    "short-hours": "array",
    "wrong-count": "array",
    "dry-mass": "interval",
    "class-swap": "interval",
    "kind": "kind",
    "src3": "snapshot",
    "header-crc": "checksum",
    "block-crc": "checksum",
    "day-crc": "checksum",
    "file-crc": "checksum",
    "truncated": "framing",
    "trailing": "framing",
}


def sha(b):
    return hashlib.sha256(b).digest()


def pack(fmt, *args):
    return struct.pack("<" + fmt, *args)


def text(s):
    return pack("I", len(s.encode())) + s.encode()


def crc(data):
    return google_crc32c.value(bytes(data))


def registry(spec):
    return pack("I", len(spec)) + b"".join(
        pack("HBBHBB", i, 1, r, u, n, n) + text(k) for i, r, u, n, k in spec
    )


def snapshot(spec, ofes, wet=False, wrong=False):
    result = bytearray()
    for i, r, u, n, _ in spec:
        shape = [ofes, 10][:n]
        if wrong and i == 1:
            shape[0] += 1
        body = pack("BBHB", 1, r, u, n) + pack("I" * n, *shape)
        if n == 0:
            body += pack("q", 500_000_000)
        elif n == 1:
            value = {1: 2, 103: 1_000_000 if wet else 0}.get(i, 0)
            body += pack(("d" if r == 2 else "q") * ofes, *([value] * ofes))
        else:
            vals = {
                2: [100_000_000] * 2,
                3: [100_000_000, 200_000_000],
                4: [30_000_000] * 2,
                5: [20_000_000] * 2,
                6: [0.1] * 2,
                7: [0.3] * 2,
                100: [15_000_000] * 2,
                900: [25_000_000] * 2,
            }.get(i, [0, 0])
            body += pack(("d" if r == 2 else "q") * 10, *vals, *([0] * 8)) * ofes
        result += pack("HI", i, len(body)) + body
    return bytes(result)


def event_arrays(minor, src, fault):
    if src:
        return b""
    if not minor:
        return b""
    water = [0.0] * 24
    sediment = [0.0] * 24
    water[0], water[23] = 1.0, 3.0
    sediment[0], sediment[23] = 3.0, 12.0
    data = pack("I24dI24d", 23 if fault == "short-hours" else 24, *water, 24, *sediment)
    if minor == 2:
        grid = [0.0] * 864
        grid[:6] = [1.0, 1.0, 2.0, 0.0, 0.0, 0.0]
        grid[-6:] = [3.0, 0.0, 0.0, 3.0, 4.0, 5.0]
        if fault == "class-swap":
            grid[1], grid[2] = 2.0, 1.0
        if fault == "dry-mass":
            grid[7], grid[1] = 1.0, 0.0
        data += pack("I864d", 863 if fault == "wrong-count" else 864, *grid)
    return data


def fixture(hill=1, legacy=None, fault=None, dry=False):
    major, minor, producer, day_minor = LEGACY.get(
        legacy, (3, 0, PROFILE["producer"], 0)
    )
    old = legacy is not None
    years = 1 if major == 1 or fault else 2
    ofes = 2 if hill == 1 else 1
    area = 300 if hill == 1 else 100
    schema = sha((HERE / "wire.json").read_bytes())
    encoding = WIRE["encoding"]
    digest = sha(registry(REG))
    spec = [row[:] for row in REG]
    if old or fault == "state-300":
        spec.insert(-2, [300, 1, 5, 0, "linear_reservoir_groundwater_storage_m3"])
    if fault == "registry-name":
        spec[0][-1] = "other"
    if old:
        schema = bytes.fromhex(
            "f09eb5f380f007a03f7f04017b31ddfe2c3801866f85da7165f913ebb86a602a"
        )
        digest = bytes.fromhex(
            "4ffee8e680e75f88ad0324fc12bd492f3e1823bc7f65fd455c2fa359e52f892c"
        )
        encoding = "ps02-si-scaled-i64-v1"
    head = bytes(32) if fault == "schema-digest" else schema
    head += pack("B", 2 if fault == "role" else 1)
    head += text(LEGACY["interval"][2] if fault == "producer" else producer)
    head += text(f"H{hill}.hbp") + text("1970-01-01T00:00:00Z")
    head += text("other" if fault == "encoding" else encoding)
    head += bytes(32) if fault == "registry-digest" else digest
    head = (
        b"WFPHBP01"
        + pack(
            "HHBI",
            4 if fault == "unknown-major" else major,
            1 if fault == "unknown-minor" else minor,
            1,
            21 + len(head),
        )
        + head
    )
    head += pack("I", crc(head + bytes(4)) ^ (fault == "header-crc"))
    head += pack("IIiHHH", hill, years, 2023, 5, ofes, 10)
    head += (
        text("other" if fault == "calendar" else WIRE["calendar"])
        + pack("HB", 1, 1)
        + text("weather.cli")
    )
    head += pack("qI5d", area * 10**9, 5, 2e-6, 1e-5, 3e-5, 1e-4, 1e-3)
    if minor == 3 or fault == "panel":
        head += (
            pack("I", 1) + text("N") + text("Nitrogen") + pack("4d", 1.0, 2.0, 3.0, 4.0)
        )
    else:
        head += pack("4d", float(fault == "reserved"), 0.0, 0.0, 0.0)
    slots = 1 if major == 1 else 366
    head += (
        pack("I", years)
        + b"".join(
            pack("IiHHHB", y + 1, 2023 + y, slots, 1, slots, 0) for y in range(years)
        )
        + registry(spec)
    )
    directory = bytearray(pack("I", slots * years))
    blocks = []
    ordinary = snapshot(spec, ofes)
    wet = snapshot(spec, ofes, True)
    for y in range(years):
        raw = bytearray()
        for j in range(1, slots + 1):
            first = y == 0 and j == 1
            pad = y == 0 and j == 366
            kind = 0
            value = 0.0
            if hill == 1 and not dry:
                if first:
                    kind = 2
                if (y, j) == (0, 2):
                    kind, value = 1, 0.125
                if (y, j) == (0, 365):
                    value = 40.0
                if (y, j) == (1, 60):
                    kind, value = 2, 2.0**-40
                if (y, j) == (1, 366):
                    value = 2.5
            if hill == 3 and first:
                value = 1.25
            if pad and fault == "pad-flux":
                value = 1.0
            if first:
                value = {
                    "nan": float("nan"),
                    "infinite": float("inf"),
                    "negative": -1.0,
                }.get(fault, value)
            tag = pack("IiHB", y + 1, 2023 + y, j, kind)
            body = tag + pack(
                "HH",
                2
                if fault == "days-v2" or (fault == "dry-last-day" and pad)
                else day_minor,
                len(spec),
            )
            if kind == 2:
                body += pack("3dqq", 4800.0, 1.0, 0.75, 13333333, 4000000000)
            if kind:
                side = 0 if fault == "kind" and kind == 1 else 300000000
                tile = 0 if kind == 2 or fault == "kind" else 150000000
                body += pack("4q", side // area, side, tile // area, tile)
            if kind == 2:
                body += pack(
                    "dqqI5dI5d",
                    3 / 3600,
                    17 * 10**9,
                    2 * 10**9,
                    5,
                    0.25,
                    0.5,
                    0.75,
                    1.0,
                    1.25,
                    5,
                    *[k / 15 for k in range(1, 6)],
                )
                body += event_arrays(day_minor if old else 2, legacy == "src3", fault)
            if old or fault == "legacy-words":
                body += pack("qq", 62500000 if first else 0, 31250000 if first else 0)
            else:
                body += pack("d", value)
            if kind == 2 and (legacy == "src3" or fault == "src3"):
                body += b"\0"
            if fault == "state-order" and first:
                body += snapshot(spec[::-1], ofes)
            elif fault == "shape" and first:
                body += snapshot(spec, ofes, wrong=True)
            else:
                body += (
                    wet
                    if kind == 2
                    or (
                        hill == 1
                        and not dry
                        and y == 0
                        and j >= 365
                        and not (pad and fault == "pad-state")
                    )
                    else ordinary
                )
            directory += tag
            if major == 1:
                directory += pack("Q", len(head) + 4 + 27 * slots + len(raw))
            else:
                directory += pack(
                    "IHI", y, j if fault == "slot" and first else j - 1, len(raw)
                )
            directory += pack(
                "II", len(body), crc(body) ^ (first and fault == "day-crc")
            )
            raw += body
        blocks.append(raw)
    data = bytearray(head) + directory
    if major == 1:
        data += blocks[0] + pack("I", crc(directory))
        footer = pack("I", slots)
    else:
        table = bytearray(pack("I", years))
        offset = len(data) + 4 + 37 * years
        stored = bytearray()
        for i, raw in enumerate(blocks):
            z = zlib.compress(raw, 1)
            table += pack(
                "IIHHQIIBII",
                i,
                i + 1,
                366,
                366,
                offset,
                len(z),
                len(raw),
                1,
                crc(z) ^ (fault == "block-crc"),
                crc(raw),
            )
            stored += z
            offset += len(z)
        data += table + stored + pack("II", crc(directory), crc(table))
        footer = pack("II", slots * years, years)
    footer += b"ENDHBP01"
    data += pack("I", crc(data + bytes(4) + footer) ^ (fault == "file-crc")) + footer
    if fault == "trailing":
        data += b"x"
    if fault == "truncated":
        data.pop()
    return bytes(data)


def main(target):
    target.mkdir()
    (target / "registry.bin").write_bytes(registry(REG))
    rows = []

    def emit(name, data, action, reason):
        dst = target / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        rows.append(
            {
                "path": "fixtures/" + name,
                "sha256": sha(data).hex(),
                "bytes": len(data),
                "expect": action,
                "reason": reason,
            }
        )

    for h, name in enumerate(["wet", "dry", "recharge-only"], 1):
        emit(f"valid/H{h}.hbp", fixture(h), "accept", name)
    emit("dry/H1.hbp", fixture(dry=True), "accept", "all-dry-network")
    for name in LEGACY:
        emit(
            "legacy/" + name + "/H1.hbp",
            fixture(legacy=name),
            "reject" if name == "prototype" else "legacy-only",
            name,
        )
    for fault, reason in FAULTS.items():
        h = 2 if fault == "dry-last-day" else 1
        emit(f"invalid/{fault}/H{h}.hbp", fixture(h, fault=fault), "reject", reason)
    # Match the final ID and calendar. No earlier mismatch may mask the version change.
    emit("mixed/H3.hbp", fixture(3, "interval"), "legacy-only", "mixed-final-hill")
    (target / "index.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
