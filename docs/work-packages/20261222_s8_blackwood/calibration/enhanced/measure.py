"""Verify every control payload and reconstruct the calibrated MC4 boundary."""

import argparse
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from run import EVENTS, FACTORS, days

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mc4"))
sys.path.insert(0, str(HERE.parent))
from struct import unpack_from

import friction
import summary
from turnover import DAY_INDEX, FIRST, SLOTS, YEAR_BLOCK, YEARS

LEFT = {"jan97": 11, "dec05": 12, "apr18": 11}


def control(file):
    data = file.read_bytes()
    start = data.index(struct.pack("<IIiH", YEARS * SLOTS, 1, FIRST, 1))
    index = np.frombuffer(data, DAY_INDEX, YEARS * SLOTS, start + 4).reshape(
        YEARS, SLOTS
    )
    blocks = {}
    for d in EVENTS.values():
        for year, j in days(d):
            k = year - FIRST
            if k not in blocks:
                record = YEAR_BLOCK.unpack_from(
                    data, start + 4 + index.nbytes + 4 + k * YEAR_BLOCK.size
                )
                pos, size, length = record[4:7]
                blocks[k] = zlib.decompress(data[pos : pos + size])
                assert len(blocks[k]) == length
            row = index[k, j - 1]
            off = int(row["offset"])
            yield year, j, blocks[k][off : off + int(row["size"])]


def payload(row, year, day):
    yr, y, j, kind, minor = unpack_from("<IiHBH", row)
    assert (yr, y, j, minor) == (year - FIRST + 1, year, day, 2) and kind in (0, 1, 2)
    pos = 15
    vol = lat = tile = 0.0
    rates = np.zeros(144, dtype=np.float32)
    if kind == 2:
        vol = unpack_from("<q", row, pos + 32)[0] * 1e-9
        pos += 40
    if kind:
        lat = unpack_from("<q", row, pos + 8)[0] * 1e-9
        tile = unpack_from("<q", row, pos + 24)[0] * 1e-9
        pos += 32
    if kind == 2:
        pos += 112 + 2 * (4 + 24 * 8)
        assert unpack_from("<I", row, pos)[0] == 144 * 6
        v = np.frombuffer(row, "<f8", 144 * 6, pos + 4)[::6]
        total = np.cumsum(v)[-1]
        assert abs(total - vol) <= 1e-9 + 1e-7 * vol
        rates[:] = float(np.float32(vol)) * v / total / 600
        pos += 4 + 144 * 6 * 8
    base = unpack_from("<q", row, pos)[0] * 1e-9
    return rates, np.float32(lat) + np.float32(tile), np.float32(base)


def gather(cal, root, ids, out):
    times = []
    holds = []
    for h in ids:
        w = root / f"work/H{h}"
        if not (w / "successful").is_file():
            errors = []
            current = None
            for line in (w / "trace.log").read_text().splitlines():
                if line.startswith("BRANCH "):
                    errors = []
                elif line.startswith("SET "):
                    _, m, y, j, ofe, *_ = line.split()
                    current = next(
                        k
                        for k, center in EVENTS.items()
                        if (int(y), int(j)) in days(center)
                    )
                elif line.startswith("CHILD FAILED"):
                    assert int(m) != 1 and f"factor={m} " in line
                    holds.append(
                        {
                            "hill": h,
                            "event": current,
                            "mode": int(m),
                            "year": int(y),
                            "day": int(j),
                            "ofe": int(ofe),
                            "reason": " ".join(errors),
                        }
                    )
                elif not line.startswith(("balance=", "distributed=", "RESTARTS ")):
                    errors.append(line)
            assert any(h == x["hill"] for x in holds), h
        for y, j, ref in control(cal / f"final/p120_t15/output/H{h}.hbp"):
            assert ref == (w / f"f1_{y}_{j}.bin").read_bytes(), (h, y, j)
        log = (w / "trace.log").read_text().splitlines()
        for line in log:
            if not line.startswith("RESTARTS "):
                continue
            _, year, m, retries = line.split()
            times.append(
                {
                    "hill": h,
                    "year": int(year),
                    "mode": int(m),
                    "restarts": int(retries),
                    "elapsed_s": float((w / f"done_{year}_{m}").read_text()),
                }
            )
    t = pd.DataFrame(times)
    assert not t.duplicated(["hill", "year", "mode"]).any()
    assert len(t) + len(holds) == len(ids) * 3 * len(FACTORS)
    pd.DataFrame(holds).to_csv(out / "holds.csv", index=False)
    t.to_csv(out / "runtimes.csv", index=False)
    result = []
    for event, center in EVENTS.items():
        keys = list(days(center))
        for m in FACTORS:
            if any(e["event"] == event and e["mode"] == m for e in holds):
                print("Held full watershed", event, m, flush=True)
                continue
            flow = np.zeros((602, 7, 144), dtype=np.float32)
            lateral = np.zeros((602, 7), dtype=np.float32)
            base = np.zeros_like(lateral)
            for h in ids:
                for i, (y, j) in enumerate(keys):
                    raw = (root / f"work/H{h}/f{m}_{y}_{j}.bin").read_bytes()
                    flow[h, i], lateral[h, i], base[h, i] = payload(raw, y, j)
            surface = flow.astype(float).sum(axis=0).ravel()
            volume = surface.sum() * 600
            elapsed = t[(t.year == keys[-1][0]) & (t["mode"] == m)]
            row = {
                "event": event,
                "mode": m,
                "hills": len(ids),
                "seconds": elapsed.elapsed_s.sum(),
                "restarts": elapsed.restarts.sum(),
                "surface_m3": volume,
                "lateral_m3": lateral.astype(float).sum(),
                "base_m3": base.astype(float).sum(),
                "surface_peak": surface.max(),
                "peak_end_min": (surface.argmax() + 1) * 10,
                "center_min": np.average(
                    (np.arange(len(surface)) + 0.5) * 10, weights=surface
                )
                if volume
                else None,
                "equivalent_h": volume / surface.max() / 3600 if volume else None,
            }
            if len(ids) == 601:
                stage = root / f"snap/m{m}"
                stage.mkdir(parents=True, exist_ok=True)
                friction.assemble(
                    cal, stage, m, event, keys, LEFT[event], flow, lateral, base
                )
                dest = root / f"results/{event}/m{m}"
                dest.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    [
                        cal / "mc/route600",
                        stage,
                        event,
                        dest,
                        *([] if m == 1 else ["0.040"]),
                    ],
                    check=True,
                )
                if m == 1:
                    for name in ["days.csv", "flow.csv"]:
                        assert (dest / name).read_bytes() == (
                            cal / f"mc/results/{event}/040-600" / name
                        ).read_bytes()
                row.update(summary.metrics(dest, center))
            result.append(row)
            print(
                event,
                m,
                round(row["surface_peak"], 2),
                round(row["seconds"], 3),
                row["restarts"],
                flush=True,
            )
    pd.DataFrame(result).to_csv(out / "comparison.csv", index=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("hills", type=int, nargs="*")
    a = p.parse_args()
    gather(a.capture, a.work, a.hills or list(range(1, 602)), a.out)
