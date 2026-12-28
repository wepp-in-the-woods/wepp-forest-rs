"""Independent, deliberately fixture-specific GW2 oracle. Standard library only."""

import datetime as dt
import hashlib
import io
import json
import math
import struct
import subprocess
import sys
import tomllib
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_bytes())


M = load("manifest.json")
EXPECTED = load("expected.json")
REG = load("registry.json")
DIGEST = M["assets"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def polynomial(byte):
    for _ in range(8):
        byte = (byte >> 1) ^ (0x82F63B78 if byte & 1 else 0)
    return byte


TABLE = list(map(polynomial, range(256)))


def crc(b):
    v = 0xFFFFFFFF
    for byte in b:
        v = TABLE[(v ^ byte) & 255] ^ (v >> 8)
    return v ^ 0xFFFFFFFF


class Reader(io.BytesIO):
    def take(self, fmt):
        fields = struct.Struct("<" + fmt)
        return fields.unpack(self.read(fields.size))

    def one(self, fmt):
        return self.take(fmt)[0]

    def string(self):
        return self.read(self.one("I")).decode()


class Fault(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Fault(reason)


def transport(data):
    # Verify every checksum before judging the meaning of a semantic mutant.
    check(data[-8:] == b"ENDHBP01", "framing")
    dc, bc, fc, n, ny = struct.unpack_from("<5I", data, len(data) - 28)
    end = struct.unpack_from("<I", data, 13)[0]
    check(fc == crc(data[:-20] + bytes(4) + data[-16:]), "checksum")
    check(
        crc(data[: end - 4] + bytes(4)) == struct.unpack_from("<I", data, end - 4)[0],
        "checksum",
    )
    # All authored files have a known first date, including malformed registries.
    start = data.index(
        struct.pack("<I", n) + b"\x01\x00\x00\x00\xe7\x07\x00\x00\x01\x00", end
    )
    table = start + 4 + 29 * n
    pos = table + 4 + 37 * ny
    assert n == ny * 366 and struct.unpack_from("<I", data, table)[0] == ny
    check(dc == crc(data[start:table]) and bc == crc(data[table:pos]), "checksum")
    records = []
    for y in range(ny):
        i, j, a, b, offset, size, total, codec, sc, rc = struct.unpack_from(
            "<IIHHQIIBII", data, table + 4 + 37 * y
        )
        assert (i, j, a, b, codec, offset) == (y, y + 1, 366, 366, 1, pos)
        stored = data[pos : pos + size]
        pos += size
        check(crc(stored) == sc, "checksum")
        stream = zlib.decompressobj()
        raw = stream.decompress(stored)
        assert stream.eof and not stream.unused_data and len(raw) == total
        check(crc(raw) == rc, "checksum")
        cursor = 0
        for k in range(366):
            entry = struct.unpack_from(
                "<IiHBIHIII", data, start + 4 + len(records) * 29
            )
            loc, length, c = entry[-3:]
            assert loc == cursor
            cursor += length
            part = raw[loc:cursor]
            check(crc(part) == c, "checksum")
            records.append((entry, part))
        assert cursor == len(raw)
    assert pos == len(data) - 28
    return Reader(data[:start]), records


def header(h, hill, ny):
    assert h.read(8) == b"WFPHBP01"
    check(h.take("HHB") == (3, 0, 1), "header")
    end = h.one("I")
    check(h.read(32).hex() == DIGEST["wire.json"] and h.one("B") == 1, "header")
    check(h.string() == M["profile"]["producer"], "header")
    assert h.string() == f"H{hill}.hbp" and h.string() == "1970-01-01T00:00:00Z"
    check(h.string() == "forest-si-scaled-i64-recharge-f64-v1", "header")
    check(h.read(32).hex() == DIGEST["fixtures/registry.bin"], "header")
    assert h.tell() + 4 == end
    h.seek(end)
    exp = EXPECTED["hills"][str(hill)]
    assert h.take("IIiHHH") == (hill, ny, 2023, 5, exp["ofes"], 10)
    check(h.string() == "wepp-gregorian-v1" and h.take("HB") == (1, 1), "metadata")
    assert h.string() == "weather.cli" and h.take("qI") == (10**9 * exp["area_m2"], 5)
    assert list(h.take("5d")) == EXPECTED["diameter_m"]
    check(h.read(32) == bytes(32), "metadata")
    assert h.one("I") == ny
    for y in range(ny):
        assert h.take("IiHHHB") == (y + 1, 2023 + y, 366, 1, 366, 0)
    check(h.read() == (HERE / "fixtures/registry.bin").read_bytes(), "registry")
    return exp


def event(r, water):
    e = EXPECTED["event"]
    peak, det, dep = r.take("dqq")
    assert (peak, det / 1e9, dep / 1e9) == (
        e["peak_m3_s"],
        e["detachment_kg"],
        e["deposition_kg"],
    )
    assert r.one("I") == 5
    mass = [c * water for c in r.take("5d")]
    assert mass == e["class_kg"] and sum(mass) == (det - dep) / 1e9
    assert r.one("I") == 5 and list(r.take("5d")) == [m / sum(mass) for m in mass]
    hours = []
    for n in range(2):
        check(r.one("I") == 24, "array")
        hours.append(r.take("24d"))
    check(r.one("I") == 864, "array")
    totals = [0.0] * 6
    for i in range(24):
        slices = [r.take("6d") for _ in range(6)]
        for j, row in enumerate(slices):
            check(
                list(row) == e["interval_m3_class_kg"].get(str(6 * i + j), [0] * 6),
                "interval",
            )
            totals = [a + b for a, b in zip(totals, row, strict=True)]
        pair = [sum(s[0] for s in slices), sum(sum(s[1:]) for s in slices)]
        assert (
            pair == [hours[0][i], hours[1][i]] == e["hourly_m3_kg"].get(str(i), [0, 0])
        )
    assert totals == [water, *mass]


def states(r, ofes, carry):
    for i, rep, unit, rank, _ in REG:
        key, size = r.take("HI")
        check(key == i, "snapshot")
        s = Reader(r.read(size))
        check(s.take("BBHB") == (1, rep, unit, rank), "snapshot")
        check(s.take("I" * rank) == (ofes, 10)[:rank], "snapshot")
        expected = EXPECTED["state_each_ofe"].get(str(i), 0)
        if rank == 2:
            expected = (expected or [0, 0]) + [0] * 8
        else:
            expected = [carry if i == 103 else expected]
        values = s.take(("d" if rep == 2 else "q") * len(expected) * ofes)
        scale = 1 if rep == 2 or i == 1 else 1e9
        check(
            [x / scale for x in values] == expected * ofes and not s.read(), "snapshot"
        )
    check(not r.read(), "snapshot")


def decode(data, hill, dry=False):
    h, records = transport(data)
    exp = header(h, hill, len(records) // 366)
    prior = None
    rows = []
    for idx, (entry, payload) in enumerate(records):
        y, j = divmod(idx, 366)
        kind = entry[3]
        check(entry[:6] == (y + 1, 2023 + y, j + 1, kind, y, j), "directory")
        r = Reader(payload)
        assert r.take("IiHB") == entry[:4]
        check(r.one("H") == 0, "day_minor")
        check(r.one("H") == 25, "snapshot")
        surface = lateral = tile = 0
        if kind == 2:
            e = EXPECTED["event"]
            assert r.take("3d") == (
                e["duration_s"],
                e["concentration_time_h"],
                e["alpha"],
            )
            depth, surface = r.take("qq")
            assert depth == round(surface / exp["area_m2"])
        if kind:
            l, lateral, t, tile = r.take("4q")
            assert (l, t) == (
                round(lateral / exp["area_m2"]),
                round(tile / exp["area_m2"]),
            )
        check(kind == (2 if surface else int(bool(lateral or tile))), "kind")
        if kind == 2:
            event(r, surface / 1e9)
        recharge = r.one("d")
        check(math.isfinite(recharge) and recharge >= 0, "recharge")
        date = dt.date(2023 + y, 1, 1) + dt.timedelta(days=j)
        snapshots = payload[r.tell() :]
        if date.year != 2023 + y:
            check(kind == 0 and recharge == 0 and prior == snapshots, "padding")
            continue
        carry = (
            EXPECTED["state_103_m_hill1"].get(str(date), 0)
            if hill == 1 and not dry
            else 0
        )
        states(r, exp["ofes"], carry)
        prior = snapshots
        row = [
            ["NO EVENT", "SUBEVENT", "EVENT"][kind],
            surface / 1e9,
            lateral / 1e9,
            tile / 1e9,
            recharge,
        ]
        assert row == ({} if dry else exp["days"]).get(
            str(date), EXPECTED["other_days"]
        ), (date, row)
        rows.append((date, row))
    return rows


def registry():
    r = Reader((HERE / "fixtures/registry.bin").read_bytes())
    assert r.one("I") == len(REG) == 25
    for i, rep, unit, rank, name in REG:
        assert i != 300 and r.take("HBBHBB") == (i, 1, rep, unit, rank, rank)
        assert r.string() == name
    assert not r.read()


def examples(rows):
    one = rows["fixtures/valid/H1.hbp"]
    case = EXPECTED["terminal_example"]
    a, b = [
        area * depth
        for area, depth in zip(case["area_m2"], case["bottom_debit_m"], strict=True)
    ]
    assert a + b == one[1][1][-1]
    assert case["terminal_lateral_m3"] == one[1][1][2]
    assert math.isclose(
        case["internal_lateral_m3"],
        b + case["terminal_lateral_m3"] + case["terminal_retained_m3"],
    )
    ctrl = HERE / "controls"

    def read(name):
        return tomllib.loads((ctrl / name).read_text())

    ids = load("ids.json")
    assert read("p1.run.toml")["schema"] == ids["hill"]
    run = read("pw0.run.toml")
    assert run["schema"] == ids["watershed"]
    config = read(run["inputs"]["channel"])
    assert config["schema"] == ids["channel"]
    (c,) = config["reaches"]
    network = M["networks"][0]
    hills = run["inputs"]["hillslopes_block"]
    assert [x["hillslope_id"] for x in hills] == network["expected_ids"]
    assert [(ctrl / x["pass_file"]).resolve() for x in hills] == [
        HERE / f for f in network["files"]
    ]
    basin = sum(h["area_m2"] for h in EXPECTED["hills"].values())
    aq = run["inputs"]["aquifer"]
    cap = 100 * 2 * c["drainable_depth_m"]
    example = EXPECTED["restart_example"]
    i = example["next_day_index"]
    assert (
        str(one[i - 1][0]) == example["date"] and str(one[i][0]) == example["next_date"]
    )
    assert one[i][0] - one[i - 1][0] == dt.timedelta(days=1)
    recharge = sum(rows[f][i - 1][1][-1] for f in network["files"])
    assert recharge == example["hill_recharge_m3"]
    s = example["opening_shallow_m3"]
    b = example["opening_aquifer_m3"]
    v = s * (1 - math.exp(-1 / c["shallow_turnover_days"]))
    d = v * (1 - c["local_return_fraction"])
    f = b - b / (1 + aq["recession_per_mm_day"] * 1000 * b / basin)
    closing = s - v + recharge + example["channel_recharge_m3"]
    for value, goal in [
        (v - d, example["spring_m3"]),
        (d, example["deep_seepage_m3"]),
        (f, example["regional_gain_m3"]),
        (min(cap, closing), example["shallow_m3"][0]),
        (max(0, closing - cap), example["pending_spill_m3"][0]),
        (b - f + d, example["aquifer_m3"]),
    ]:
        assert math.isclose(value, goal, rel_tol=1e-14)


def legacy_check(row, data):
    profile = M["legacy_profiles"][row["legacy_profile"]]
    h = Reader(data)
    h.seek(8)
    assert h.take("HH") == (profile["major"], profile["minor"])
    h.seek(50)
    assert h.string() == profile["producer"]
    if profile["major"] == 1:
        return
    _, records = transport(data)
    assert all(
        struct.unpack_from("<H", p, 11)[0] == profile["day_minor"] for _, p in records
    )
    if row["legacy_profile"] not in ("panel", "interval"):
        return
    # Exactly the same EVENT through the final class, then two withdrawals.
    _, ref = transport((HERE / f"fixtures/valid/H{row['hill']}.hbp").read_bytes())
    for idx, ((_, p), (_, new)) in enumerate(zip(records, ref, strict=True)):
        kind = p[10]
        end = 15 + (32 if kind else 0) + (40 + 112 + 392 + 6916 if kind == 2 else 0)
        assert p[:11] == new[:11] and p[15:end] == new[15:end]
        legacy = EXPECTED["legacy"]
        base, seep = struct.unpack_from("<2q", p, end)
        first = idx == 0
        assert base / 1e9 == (legacy["first_day_baseflow_m3"] if first else 0)
        assert seep / 1e9 == (legacy["first_day_seepage_m3"] if first else 0)
        reader = Reader(p[end + 16 :])
        seen = []
        for _ in range(26):
            key, size = reader.take("HI")
            seen.append(key)
            body = reader.read(size)
            if key == 300:
                assert (
                    struct.unpack_from("<q", body, 5)[0] / 1e9 == legacy["state_300_m3"]
                )
        assert 300 in seen and [key for key in seen if key != 300] == [
            r[0] for r in REG
        ]
        assert not reader.read()


def identities():
    specs = load("interfaces.json")
    vectors = load("keys.json")
    for name, case in vectors.items():
        fields = specs["keys"][name]
        values = case["values"]
        assert len(values) == len(fields)
        assert sha(json.dumps(values, separators=(",", ":")).encode()) == case["sha256"]
    for child, parent in [
        ("receipt", "hill"),
        ("watershed", "receipt"),
        ("restart", "watershed"),
    ]:
        assert vectors[child]["values"][1] == vectors[parent]["sha256"]
    assert vectors["hill"]["values"][2:4] == [
        DIGEST["wire.json"],
        DIGEST["fixtures/registry.bin"],
    ]
    assert vectors["receipt"]["values"][2] == [
        [i, sha((HERE / f"fixtures/valid/H{i}.hbp").read_bytes())] for i in (1, 2, 3)
    ]
    restart = EXPECTED["restart_example"]
    state = vectors["restart"]["values"]
    assert state[2] == restart["next_date"]
    assert [
        struct.unpack(">d", bytes.fromhex(x))[0]
        for x in [state[3][0], state[4][0], state[5]]
    ] == [
        restart["shallow_m3"][0],
        restart["pending_spill_m3"][0],
        restart["aquifer_m3"],
    ]


def main():
    assert crc(b"123456789") == 0xE3069283
    for path, digest in DIGEST.items():
        assert sha((HERE / path).read_bytes()) == digest, path
    assert M["suite"] == load("ids.json")["suite"]
    assert M["profile"] == load("wire.json")["profile"]
    registry()
    files = M["files"]
    assert {HERE / r["path"] for r in files} == set((HERE / "fixtures").rglob("*.hbp"))
    rows = {}
    approved = {}
    args = []
    for row in files:
        path = row["path"]
        data = (HERE / path).read_bytes()
        assert sha(data) == row["sha256"] and len(data) == row["bytes"], path
        args.extend(
            [
                str(HERE / path),
                str(row["hill"]),
                str(row["legacy_slots"]),
                row["reason"],
            ]
        )
        if "legacy_profile" in row:
            legacy_check(row, data)
            assert row["expect"] != "accept"
            continue
        try:
            result = decode(data, row["hill"], row["reason"] == "all-dry-network")
        except Fault as fault:
            assert row["expect"] == "reject" and str(fault) == row["reason"], (
                path,
                fault,
            )
        else:
            assert row["expect"] == "accept", path
            assert len(result) == EXPECTED["calendar"]["real_days"]
            rows[path] = result
            approved[path] = row["hill"]
    for network in M["networks"]:
        ids = [approved.get(p) for p in network["files"]]
        assert (ids == network["expected_ids"]) == network["publish"]
    identities()
    examples(rows)
    print(
        f"{len(files)} passes, {len(rows)} accepted histories, {len(M['networks'])} network expectations. Debit and restart examples agree."
    )
    if len(sys.argv) > 1:
        subprocess.run([sys.argv[1], str(HERE / "controls"), *args], check=True)
        print("Legacy Rust probe and native channel inputs passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main()
