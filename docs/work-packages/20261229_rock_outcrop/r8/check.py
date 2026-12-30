"""Verify decoded Cedar exports, equivalent storage and process receipts."""

import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np


def states(path):
    data = path.read_bytes()
    get = struct.unpack_from
    assert get("<HH", data, 8) == (3, 0)
    n = 24 * 366
    start = data.index(struct.pack("<IIiH", n, 1, 1980, 1), get("<I", data, 13)[0])
    for year in range(24):
        pos, size = get("<QI", data, start + 4 + 29 * n + 4 + 37 * year + 12)
        raw = zlib.decompress(data[pos : pos + size])
        for day in range(366):
            row = get("<IiHBIHIII", data, start + 4 + 29 * (year * 366 + day))
            k = row[-3] + 15 + (0, 32, 7492)[row[3]] + 8
            snapshot = {}
            for _ in range(25):
                field, length, required, kind, _unit, rank, count = get(
                    "<HIBBHBI", raw, k
                )
                assert required and rank in (1, 2)
                cells = 10 if rank == 2 else 1
                values = np.frombuffer(
                    raw, "<i8" if kind == 1 else "<f8", count * cells, k + 11 + 4 * rank
                )
                snapshot[field] = values.reshape(count, cells)
                k += length + 6
            assert k == row[-3] + row[-2]
            yield snapshot


def inspect(path, reference, profile):
    idx = [i for i, o in enumerate(profile) if o["mineral"] is None]
    cold = 0
    seen = set()
    for step, (state, old) in enumerate(
        zip(states(path), states(reference), strict=True)
    ):
        if idx:
            assert (state[1][idx] == 1).all()
            for key in (2, 3, 4, 5, 6, 7, 100, 101, 102, *range(202, 211), 900, 901):
                assert not state[key][idx].any(), (step, key)
            for i in idx:
                if state[200][i, 0] > 0:
                    seen.add(i)
        else:
            for key in (1, 2, 3, 102, 103, 104, 200, 201, 202, 203, 204, 205, 206):
                assert np.array_equal(state[key], old[key]), (step, key)
            cold += state[901].any()
            if step == 0:
                share = np.array([1 - o["rock_area_fraction"] for o in profile])[
                    :, None
                ]
                for key in (4, 5, 6, 7, 100, 900, 901):
                    # Independently rounded f32 state products and 1 nm storage encoding.
                    assert np.allclose(
                        state[key],
                        share * old[key],
                        rtol=4 * np.finfo("f").eps,
                        atol=1.01 if key not in (6, 7) else 0.0,
                    )
    assert set(idx) == seen
    if not idx:
        assert cold > 0


def compare(root, archive, end, exe):
    for h in (790, 793):
        assert (
            (root / str(h) / "base.hbp").read_bytes()
            == (root / str(h) / "legacy.hbp").read_bytes()
            == (root / str(h) / "M.hbp").read_bytes()
        )
    assert (root / "862/D0.hbp").read_bytes() == (root / "862/repeat.hbp").read_bytes()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "case",
            "hill",
            "days",
            "different_days",
            "max_daily_water_delta_m3",
            "surface_m3",
            "lateral_m3",
            "tile_m3",
            "recharge_m3",
            "detach_kg",
            "deposit_kg",
            "export_kg",
            "hill_max_abs_m3",
            "wall_s",
            "user_s",
            "system_s",
            "rss_KiB",
            "sha256",
        ]
    )
    for path in sorted(root.glob("*/*.hbp")):
        case, h = path.stem, path.parent.name
        args = [exe, h, path]
        if case in ("contact", "D0"):
            ref = (
                end / "C" / h / "pass.hbp"
                if case == "contact"
                else archive / "D0" / h / "pass.hbp"
            )
            args.append(ref)
            inspect(
                path, ref, json.loads(path.with_suffix(".yaml").read_text())["ofes"]
            )
        row = subprocess.check_output(args, text=True).strip().split(",")
        assert row[1] == "8766"
        if case == "D0":
            assert row[2] == "0"
        log = path.with_suffix(".log").read_text()
        match = re.search(r"balance=hill days=8766 .*?max_signed_m3=(\S+)", log)
        writer.writerow(
            [
                case,
                *row,
                abs(float(match[1])),
                *path.with_suffix(".time").read_text().strip().split(","),
                hashlib.sha256(path.read_bytes()).hexdigest(),
            ]
        )
        sys.stdout.flush()


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
