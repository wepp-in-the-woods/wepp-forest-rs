"""Rebuild external MC4 rates for January 1–4 only. Require exact control."""

import argparse
import csv
import struct
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import summary

HERE = Path(__file__).resolve().parent
DAY_BYTES = 4052  # snapshot.rs plus accepted 145 ordinates and physical closing stock
N = 144
F = np.float32


def hills(folder):
    rates = np.zeros((602, 4, N), dtype=F)
    lateral = np.zeros((602, 4), dtype=F)
    base = np.zeros_like(lateral)
    for h in range(1, 602):
        with (folder / f"H{h}.csv").open() as src:
            rows = list(csv.DictReader(src))
        assert len(rows) == 4
        for i, row in enumerate(rows):
            assert int(row["hill"]) == h and row["date"] == f"1997-01-{i + 1:02}"
            v = np.array([float(row[f"v{j:03}"]) for j in range(N)])
            volume = F(float(row["surface_m3"]))
            total = np.cumsum(v)[-1]
            if total > 0:
                rates[h, i] = float(volume) * v / total / 600
            else:
                assert volume == 0
            lateral[h, i] = F(float(row["lateral_m3"])) + F(float(row["tile_m3"]))
            base[h, i] = F(float(row["base_m3"]))
    return rates, lateral, base


def stage(cal, factor):
    folder = cal / "mc/friction" / f"f{factor}"
    folder.mkdir(parents=True, exist_ok=True)
    rates, lateral, base = hills(cal / "friction" / f"f{factor}")
    return assemble(
        cal,
        folder,
        factor,
        "jan97",
        [(1997, i + 1) for i in range(4)],
        8,
        rates,
        lateral,
        base,
    )


def assemble(cal, folder, factor, event, dates, days_left, rates, lateral, base):
    """Insert consecutive days in a private copy and verify the full control."""
    count_days = len(dates)
    assert rates.shape == (602, count_days, N)
    a = pd.read_csv(HERE.parent / "areas.csv").groupby("hill").area_m2.sum()
    hill_area = np.r_[0, a.loc[1:601].to_numpy()].astype(F)
    area = np.zeros(315, dtype=F)
    held = np.zeros((315, count_days), dtype=F)
    used = []
    for k in range(315):
        name = f"{event}-{k}"
        b = bytearray((cal / "mc/n040/snap" / name).read_bytes())
        width, length, _, _, _, count = struct.unpack_from("<5fI", b)
        parents = list(struct.unpack_from(f"<{count}I", b, 24))
        ids = list(struct.unpack_from("<3i", b, 24 + 4 * count))
        used.extend(i for i in ids if i)
        left, right, head = hill_area[ids]
        upper = sum(area[parents], F(0)) if parents else head
        area[k] = upper + (left + right + F(width) * F(length))
        up = sum(held[parents], np.zeros(count_days, dtype=F))
        local = base[ids]
        if area[k] / F(10000) < 1:  # gwcoeff.txt, fourth line
            held[k] = up + local.sum(axis=0)
            local[:] = 0
        else:
            local[2] += up
        source = np.zeros((count_days, 2, N), dtype="<f4")
        for slot, h in enumerate(ids):
            target = source[:, 0 if slot == 2 else 1, :]
            target += rates[h]
            target += ((lateral[h] + local[slot]) / F(86400))[:, None]
        for i, values in enumerate(source):
            start = len(b) - (days_left - i) * DAY_BYTES
            assert struct.unpack_from("<II", b, start) == dates[i]
            orig = np.frombuffer(b, "<f4", 2 * N, start + 8).reshape(2, N)
            if factor == 1:
                np.testing.assert_array_equal(values, orig, err_msg=f"{k=} {ids=} {i=}")
            else:
                orig[:] = values
        (folder / name).write_bytes(b)
    assert sorted(used) == list(range(1, 602))
    print("Assembled", factor, "×", len(used), "hills", flush=True)
    return folder


def run(cal, dest, summarize):
    mc = cal / "mc"
    results = mc / "friction/results"
    rows = []
    for factor in (1, 4, 16):
        inputs = None if summarize else stage(cal, factor)
        for step in (600, 30, 5):
            for n in (0.04, 0.1):
                if factor == 1 and (step != 600 or n != 0.04):
                    out = (
                        mc
                        / "results/jan97"
                        / f"{'040' if n == 0.04 else 'same'}-{step}"
                    )
                else:
                    out = results / f"f{factor}-{round(1000 * n):03}-{step}"
                    if not summarize:
                        out.mkdir(parents=True, exist_ok=True)
                        param = [] if factor == 1 else [str(n)]
                        subprocess.run(
                            [mc / f"route{step}", inputs, "jan97", out, *param],
                            check=True,
                        )
                    if factor == 1:
                        for path in ("days.csv", "flow.csv"):
                            assert (out / path).read_bytes() == (
                                mc / "results/jan97/040-600" / path
                            ).read_bytes()
                metrics = summary.metrics(out, "1997-01-01")
                rows.append(dict(friction=factor, n=n, history_n=0.04, **metrics))
                print(
                    factor, n, step, metrics["peak_m3_s"], metrics["peak_s"], flush=True
                )
    pd.DataFrame(rows).to_csv(dest / "friction.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calibration", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument(
        "--summarize", action="store_true", help="Read previously verified reroutes"
    )
    args = parser.parse_args()
    run(args.calibration, args.dest, args.summarize)
