"""Independent wire comparison, reader parity and debit reconciliation."""
import calendar
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import zlib

import pyarrow as pa
import pyarrow.parquet as pq
import wepppyo3.wepp_interchange as native

ROOT = Path(sys.argv[1]).resolve()
GW2 = Path(__file__).resolve().parents[1] / "gw2"
FIELDS = json.loads((GW2 / "interfaces.json").read_bytes())["tables"]["projection"]["fields"]
TYPES = {"f64": pa.float64(), "date32": pa.date32(), "u32": pa.uint32(), "u8": pa.uint8(),
         "f64[5]": pa.list_(pa.field("element", pa.float64(), nullable=False), 5)}
SCHEMA = pa.schema([pa.field(k, TYPES[v], nullable=False) for k, v in FIELDS],
                   metadata={"schema": json.loads((GW2 / "ids.json").read_bytes())["projection"]})


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def scaled(x):
    # PS02 stores the nearest nano-unit after the legacy REAL conversion.
    fraction, integer = math.modf(f32(x) / 1e-9)
    return int(integer) + (fraction >= .5)


def records(data, hill, legacy):
    get = struct.unpack_from
    assert get("<HH", data, 8) == ((2, 2) if legacy else (3, 0))
    end = get("<I", data, 13)[0]
    n, ny = get("<II", data, len(data) - 16)
    assert get("<IIi", data, end) == (hill, ny, 1980)
    start = data.index(struct.pack("<IIiH", n, 1, 1980, 1), end)
    table = start + 4 + 29 * n
    assert n == ny * 366 and get("<I", data, table)[0] == ny
    for y in range(ny):
        pos, size = get("<QI", data, table + 4 + y * 37 + 12)
        raw = zlib.decompress(data[pos:pos + size])
        cursor = 0
        for j in range(366):
            row = get("<IiHBIHIII", data, start + 4 + (366 * y + j) * 29)
            offset, length = row[-3:-1]
            assert offset == cursor
            cursor += length
            p = raw[offset:cursor]
            year, slot, kind = row[1:4]
            assert (year, slot) == (1980 + y, j + 1)
            assert get("<IiHB", p) == row[:4]
            assert get("<HH", p, 11) == ((2, 26) if legacy else (0, 25))
            # EVENT scalars, both 24-hour arrays, then 144 water/class rows.
            stop = 15 + [0, 32, 40 + 32 + 24 + 2 * 44 + 2 * 196 + 4 + 144 * 48][kind]
            groundwater = get("<qq" if legacy else "<d", p, stop)
            ix = stop + (16 if legacy else 8)
            states = []
            while ix < length:
                tag, num = get("<HI", p, ix)
                states.append((tag, p[ix+6:ix+6+num]))
                ix += 6 + num
            assert ix == length and len(states) == 25 + legacy
            yield (year, slot, kind), p[15:stop], groundwater, states
        assert cursor == len(raw)


def ledger(hill):
    days = {}
    cells = []
    with (ROOT / f"obs-{hill}.log").open() as f:
        for line in f:
            if line.startswith(("ofe,", "cell,")):
                tag, y, j, ix, area, *values = line.strip().split(",")
                key = int(y), int(j)
                # Rust prints area as f32 with shortest round-trip formatting.
                row = [f32(float(area)), *map(float, values)]
                if tag == "ofe":
                    group = days.setdefault(key, [])
                    assert len(group) == int(ix)
                    group.append(row)
                elif hill == 2:
                    cells.append((key, row))
    return days, cells


def terminal(days, cells):
    for key, row in cells:
        area, hour, step, donor, opening, incoming, above, close, lateral, down, cap, guard = row
        assert days[key][-2][0] == 2 * area and days[key][-1][0] == area
        assert math.isclose(donor, incoming * area, rel_tol=4 * sys.float_info.epsilon)
        assert opening > guard and 0 < down <= cap and lateral > 0
        assert abs(math.fsum([opening, incoming, above, -close, -lateral, -down])) <= 4 * math.ulp(close)
    assert cells and cells[0][0] == (1980, 1)
    assert cells[0][1][-3] == cells[0][1][-2]
    # 120 mm partial cell and 10 m restriction in series. Allow REAL rounding
    # of the inputs, thicknesses, conversions and series arithmetic.
    k = 10.12 / (0.12 / 21.3038 + 10 / 0.04294871794871795)
    assert math.isclose(cells[0][1][-3] * 8000, k, rel_tol=12 * 2**-24)
    print("H2 wet terminal witnesses", len(cells), "first", cells[0])


def compare(hill):
    hbp = ROOT / "multi" / f"H{hill}.hbp"
    new = hbp.read_bytes()
    old = (ROOT / f"v1-{hill}.hbp").read_bytes()
    assert new == (ROOT / f"v2-{hill}.hbp").read_bytes() == (ROOT / f"obs-{hill}.hbp").read_bytes()
    native_rows = native.read_recharge_hbp(str(hbp), hill)
    assert native_rows == native.read_recharge_hbp_bytes(new, hill)
    proj = pq.read_table(hbp.parent / "interchange" / f"H{hill}.recharge.parquet")
    assert proj.schema.equals(SCHEMA, check_metadata=True)
    cols = proj.to_pydict()
    cols["date"] = list(map(str, cols["date"]))
    assert cols == native_rows
    rust = iter(subprocess.check_output([ROOT / "read", hbp, str(hill)], text=True).splitlines())
    days, cells = ledger(hill)
    if hill == 2:
        terminal(days, cells)
    config = ROOT / "decks" / str(hill) / "gwcoeff.txt"
    initial, bf, ds, _ = [float(line.split()[0]) for line in config.read_text().splitlines() if line]
    area = 0.
    for row in days[1980, 1]:
        area = f32(area + row[0])
    storage = initial / 1000 * area
    base = seep = error = 0.
    n = pads = leap = only = 0
    for a, b in zip(records(old, hill, True), records(new, hill, False), strict=True):
        key, event, (vol,), states = b
        year, j, kind = key
        assert a[:2] == b[:2] and [pair for pair in a[3] if pair[0] != 300] == states
        stock = struct.unpack_from("<q", dict(a[3])[300], 5)[0]
        if j == 366 and not calendar.isleap(year):
            assert kind == 0 and vol == 0 and a[2] == (0, 0)
            assert a[3] == prior
            pads += 1
            continue
        prior = a[3]
        leap += j == 366
        only += kind == 0 and vol > 0
        date = dt.date(year, 1, 1) + dt.timedelta(days=j-1)
        assert (str(date), kind, hill) == tuple(cols[k][n] for k in ("date", "kind", "hillslope_id"))
        r = next(rust).split(",")
        assert tuple(map(int, r[:3])) == key
        water = [cols[k][n] for k, _ in FIELDS[3:7]]
        assert list(map(float, r[3:])) == water + cols["class_kg"][n]
        assert vol == water[3]
        rows = days[year, j]
        # Substep volume sum vs. depth first, then area per OFE.
        independent = math.fsum(row[1] for row in rows)
        error = max(error, abs(independent - vol))
        assert math.isclose(independent, vol, rel_tol=(8 + 24 + len(rows)) * sys.float_info.epsilon)
        ordered = tiles = 0.
        for _, debit, export, posted, tile in rows:
            assert math.isclose(debit, posted, rel_tol=32 * sys.float_info.epsilon)
            ordered += posted
            tiles += tile
        assert vol == ordered
        assert water[1:3] == [scaled(v) * 1e-9 for v in (rows[-1][2], tiles)], (key, rows, water)
        storage = storage + vol - base - seep
        base, seep = bf * storage, ds * storage
        assert (stock, *a[2]) == tuple(map(scaled, (storage, base, seep))), (key, stock, a[2], storage, base, seep)
        n += 1
    assert n == len(days) == proj.num_rows and next(rust, None) is None
    if hill == 102:
        assert not any(cols["kind"]) and not any(cols["bottom_drainage_m3"])
    if hill == 3:
        assert any(cols["tile_m3"])
    if hill == 581:
        assert only > 0 and n == 16802
    result = [hill, n, sum(map(len, days.values())), pads, leap, only,
              *(cols["kind"].count(i) for i in range(3)),
              *(math.fsum(cols[k]) for k, _ in FIELDS[3:8]), error, len(old), len(new),
              hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest()]
    print(*result[:-2])
    return result


def manifest(directory):
    return {f.relative_to(directory): hashlib.sha256(f.read_bytes()).digest()
            for f in directory.rglob("*") if f.is_file()}


if __name__ == "__main__":
    files = manifest(ROOT / "multi")
    assert files == manifest(ROOT / "single")
    assert all(p.name not in ("H.pass.parquet", "H.reporting.json") for p in files)
    with (ROOT / "results.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("hill days ofe_days pads leap366 recharge_only none subevent event surface_m3 lateral_m3 tile_m3 bottom_m3 sediment_kg max_debit_gap_m3 legacy_bytes new_bytes legacy_sha256 new_sha256".split())
        for i in (2, 3, 101, 102, 581):
            out.writerow(compare(i))
