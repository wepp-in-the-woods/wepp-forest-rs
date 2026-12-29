"""Compare every HBP event payload and all unchanged end-of-day state to GW0."""

import calendar
import csv
import hashlib
import json
import math
import struct
import sys
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

GW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GW / "gw5"))
from verify import records, SCHEMA

sys.path.insert(0, str(GW / "gw01"))
from prepare import roots, passes


def area(raw):
    # Frozen HBP 3.0 header, fixed dimensions, calendar and climate name.
    cursor = struct.unpack_from("<I", raw, 13)[0] + 18
    for extra in (3, 0):
        cursor += 4 + struct.unpack_from("<I", raw, cursor)[0] + extra
    return struct.unpack_from("<q", raw, cursor)[0] * 1e-9


def compare(args):
    i, original, old_hash, new_root = args
    old = original.read_bytes()
    path = new_root / f"H{i}.hbp"
    new = path.read_bytes()
    assert hashlib.sha256(old).hexdigest() == old_hash
    projection = pq.read_table(
        new_root / f"interchange/H{i}.recharge.parquet", use_threads=False
    )
    assert projection.schema.equals(SCHEMA, check_metadata=True)
    volumes = projection["bottom_drainage_m3"].to_numpy()
    assert np.isfinite(volumes).all() and (volumes >= 0).all()
    n = events = 0
    for a, b in zip(records(old, i, True), records(new, i, False), strict=True):
        date, event, (vol,), states = b
        assert a[:2] == (date, event), (path, date, "event or timings")
        assert [s for s in a[3] if s[0] != 300] == states, (path, date, "state")
        if date[1] == 366 and not calendar.isleap(date[0]):
            assert vol == 0
            continue
        assert volumes[n] == vol
        events += date[2] == 2
        n += 1
    assert n == len(volumes)
    return (
        i,
        area(new),
        n,
        events,
        volumes.sum(),
        len(old),
        len(new),
        old_hash,
        hashlib.sha256(new).hexdigest(),
    )


def controls(folder, rows):
    path = folder / "runs"
    base = (path / "pw0.run.toml").read_text()
    inputs = tomllib.loads(base)["inputs"]
    channel = (path / inputs["channel"]).read_text()
    topo = np.loadtxt(path / inputs["structure"], skiprows=1, dtype=int)
    slopes = (path / inputs["slope"]).read_text().splitlines()
    widths = [float(l.split()[1]) for l in slopes[2::3]]
    lengths = [float(l.split()[1]) for l in slopes[3::3]]
    foot = [a * b for a, b in zip(widths, lengths, strict=True)]
    hills = {r[0]: r[1] for r in rows}
    direct = [sum(hills[h] for h in group[1:4] if h) for group in topo]
    basin = sum(direct)
    assert math.isclose(basin, sum(hills.values()), rel_tol=1e-13)
    extra = 0.1 * basin - 0.6 * sum(foot)
    assert extra >= 0
    for fraction in (0, 50):
        name = f"local{fraction}"
        text = channel
        for i, (a, local) in enumerate(zip(foot, direct, strict=True), 1):
            depth = 0.6 + extra * (local / basin) / a
            text += f"""
[[reaches]]
reach_id = {i}
drainable_depth_m = {depth}
shallow_turnover_days = 30.0
local_return_fraction = {fraction / 100}
initial_shallow_fraction = 0.0
"""
        (path / f"{name}.channel.toml").write_text(text)
        (path / f"{name}.toml").write_text(
            base.replace("pw0.channel.toml", f"{name}.channel.toml")
        )


def check(src, root, case):
    folder = root / case
    receipt = json.loads((folder / "output/H.recharge.json").read_text())
    args = [
        (i, src / f"output/H{i}.hbp", digest, folder / "output")
        for i, digest in sorted(passes(case).items())
    ]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(compare, args))
    assert receipt["receipt"]["values"][2] == [[r[0], r[-1]] for r in rows]
    controls(folder, rows)
    with (folder / "verified.csv").open("w") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            "hill area_m2 days events recharge_m3 old_bytes new_bytes old_sha256 new_sha256".split()
        )
        writer.writerows(rows)
    print(case, len(rows), "matches", sum(r[2] for r in rows), "days", flush=True)


if __name__ == "__main__":
    assert sys.flags.optimize == 0
    a, b, root = map(Path, sys.argv[1:4])
    for case in sys.argv[4:]:
        check(roots(a, b)[case], root, case)
