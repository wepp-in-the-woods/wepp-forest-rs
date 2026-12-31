"""Verify D7b controls and extract local hourly recharge in m³, in date order."""

import csv
import datetime as dt
import json
import math
import struct
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gw01"))
from prepare import deck, passes, sha


def extract(root, scratch, case, folder, reach, hills):
    runs = root / folder / "runs"
    inputs = tomllib.loads((runs / deck(case)).read_text())["inputs"]
    structure = (runs / inputs["structure"]).read_text().splitlines()
    assert sorted(int(h) for h in structure[reach].split()[1:4] if h != "0") == hills
    slope = (runs / inputs["slope"]).read_text().splitlines()
    width = float(slope[3 * reach - 1].split()[1])
    length = float(slope[3 * reach].split()[1])
    hashes = passes(case)
    hourly = {}
    areas = []
    size = 0
    years = 46 if case == "Rule" else 24
    n = (dt.date(1980 + years, 1, 1) - dt.date(1980, 1, 1)).days
    worst = 0.0
    for hill in hills:
        base = scratch / f"{folder}{hill}"
        hbp = base.with_suffix(".hbp")
        assert (
            sha(hbp) == hashes[hill] == sha(root / folder / "output" / f"H{hill}.hbp")
        )
        # Read only the identity, count and area of the SHA-pinned 2.2 control.
        data = hbp.read_bytes()
        assert data[:12] == b"WFPHBP01\x02\0\x02\0"
        start = struct.unpack_from("<I", data, 13)[0]
        identity, count, first, _, ofes, _ = struct.unpack_from("<IIiHHH", data, start)
        assert (identity, count, first) == (hill, years, 1980)
        size += ofes
        pos = start + 18
        pos += 4 + struct.unpack_from("<I", data, pos)[0] + 3
        pos += 4 + struct.unpack_from("<I", data, pos)[0]
        areas.append(struct.unpack_from("<q", data, pos)[0] * 1e-9)
        seen = set()
        with base.with_suffix(".log").open() as f:
            for line in f:
                if not line.startswith("gw4,"):
                    continue
                _, year, j, i, _, daily, samples = line.split(",", 6)
                day = dt.date(int(year), 1, 1) + dt.timedelta(days=int(j) - 1)
                assert day.year == int(year) and int(j) >= 1 and 0 <= int(i) < ofes
                assert (day, i) not in seen
                seen.add((day, i))
                q = json.loads(samples)
                assert len(q) == 24 and all(math.isfinite(x) and x >= 0 for x in q)
                error = abs(math.fsum(q) - float(daily))
                worst = max(worst, error)
                # 24 sequential additions, scale, and comparison to a rounded fsum.
                assert error <= 27 * 2**-53 * float(daily)
                hourly.setdefault(day, {})[hill, int(i)] = q
        assert len(seen) == n * ofes
    assert len(hourly) == n
    out = scratch / f"{case}.csv"
    with out.open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([length, width, math.fsum(areas)])
        for i in range(n):
            date = dt.date(1980, 1, 1) + dt.timedelta(days=i)
            q = hourly[date]
            assert len(q) == size
            writer.writerow(
                [date, *map(math.fsum, zip(*(q[k] for k in sorted(q)), strict=True))]
            )
    print(case, n, length, width, areas, worst, sha(out))


if __name__ == "__main__":
    root, scratch = map(Path, sys.argv[1:])
    extract(root, scratch, "Rule", "blackwood", 261, [101, 102])
    extract(root, scratch, "Map", "map", 371, [1, 2])
