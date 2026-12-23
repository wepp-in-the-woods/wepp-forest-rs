"""Manually launched calibrated January 1997 event-only friction sensitivity."""

import argparse
import csv
import hashlib
import subprocess as sp
import sys
import time
import tomllib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime
from pathlib import Path
from struct import unpack_from

import numpy as np

HERE = Path(__file__).resolve().parent
INPUTS = {
    name: dg
    for dg, name in map(str.split, (HERE / "inputs.sha256").read_text().splitlines())
}
with (HERE / "control.csv").open() as stream:
    CONTROL = {int(r["hill"]): r for r in csv.DictReader(stream)}


def write(path, rows):
    with (HERE / path).open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


FACTORS = (1, 4, 16)
STEPS = [f"v{k:03d}" for k in range(144)]
FIELDS = [
    "area_m2",
    "alpha_source",
    "alpha_applied",
    "precip_mm",
    "liquid_m3",
    "net_m3",
    "excess_m3",
    "entry_m3",
    "reinfiltration_m3",
    "capture_m3",
    "returns_m3",
    "mobile_open_m3",
    "retained_open_m3",
    "transit_open_m3",
    "mobile_close_m3",
    "retained_close_m3",
    "transit_close_m3",
    "soil_open_m3",
    "soil_close_m3",
    "intake_m3",
    "outlet_m3",
    "lat_in_m3",
    "lat_out_m3",
    "deep_m3",
    "tile_m3",
    "soil_et_m3",
    "swe_close_m3",
    "ks_m_s",
    "depression_m",
    "slope",
]
MELT = [f"melt_rate_h{i:02d}_m_s" for i in range(24)]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def archived(h):
    for j in range(1, 5):
        p = HERE / f"control/H{h}_{j}.bin"
        assert digest(p) == CONTROL[h][f"jan_{j}_sha256"]
        yield p.read_bytes()


def decode(h, slot, row):
    yr, y, j, kind, minor = unpack_from("<IiHBH", row)
    assert (yr, y, j, minor) == (18, 1997, slot, 2) and kind in (0, 1, 2)
    pos = 15
    vol = lat = tile = 0.0
    q = np.zeros(144)
    if kind == 2:
        vol = unpack_from("<q", row, pos + 32)[0] * 1e-9
        pos += 40
    if kind:
        lat = unpack_from("<q", row, pos + 8)[0] * 1e-9
        tile = unpack_from("<q", row, pos + 24)[0] * 1e-9
        pos += 32
    if kind == 2:
        pos += 112
        assert unpack_from("<I", row, pos)[0] == 24
        hours = np.frombuffer(row, "<f8", 24, pos + 4)
        pos += 2 * (4 + 24 * 8)
        assert unpack_from("<I", row, pos)[0] == 144 * 6
        q = np.frombuffer(row, "<f8", 144 * 6, pos + 4)[::6]
        assert abs(q.sum() - vol) <= 1e-9 + 1e-7 * vol
        assert np.allclose(q.reshape(24, 6).sum(axis=1), hours, rtol=1e-6, atol=1e-8)
        pos += 4 + 144 * 6 * 8
    base = unpack_from("<q", row, pos)[0] * 1e-9
    assert min(vol, lat, tile, base, *q) >= 0 and np.isfinite(q).all()
    return dict(
        hill=h,
        date=f"1997-01-{slot:02d}",
        surface_m3=vol,
        lateral_m3=lat,
        tile_m3=tile,
        base_m3=base,
        **dict(zip(STEPS, q)),
    )


def check_deck(h):
    deck = HERE / f"inputs/p{h}.run.toml"
    t = tomllib.loads(deck.read_text())
    assert (
        t["years"] == 46
        and t["hillslope_id"] == h
        and t["water_balance"] == "hourly"
        and t["distributed_hydrology"]
    )
    assert t["inputs"]["snow"] == {"rst": -1.5, "newsnw": 100.0, "ssd": 250.0}
    paths = [deck] + [
        deck.parent / v for v in t["inputs"].values() if isinstance(v, str)
    ]
    hashes = [(digest(p), p.name) for p in paths]
    # These bytes matched the original and final calibrated campaigns.
    for dg, name in hashes:
        assert INPUTS["inputs/" + name] == dg, (h, name)
    return deck, hashes, int((deck.parent / f"p{h}.slp").read_text().splitlines()[1])


def accepted(h, folder, ofes):
    observed = (folder / "trace.log").read_text().splitlines()
    assert [s for s in observed if s.startswith("BRANCH")] == [
        f"BRANCH factor={m} threads=1" for m in FACTORS
    ]
    assert (
        len([s for s in observed if s.startswith("balance=") and "days=6214 " in s])
        == 15
    )
    rows = []
    for line in observed:
        if line.startswith("PLANE,"):
            _, factor, day, o, *nums = line.split(",")
            assert len(nums) == len(FIELDS + MELT)
            vals = dict(zip(FIELDS + MELT, map(float, nums)))
            assert np.isfinite(list(vals.values())).all()
            assert np.float32(vals["alpha_source"]) / np.float32(
                np.sqrt(int(factor))
            ) == np.float32(vals["alpha_applied"])
            rows.append(
                dict(hill=h, factor=int(factor), day=int(day), ofe=int(o), **vals)
            )
    assert [(v["factor"], v["day"], v["ofe"]) for v in rows] == [
        (m, j, i) for m in FACTORS for j in range(1, 5) for i in range(1, ofes + 1)
    ]
    write(folder / "ofes.csv", rows)
    old = list(archived(h))
    for m in FACTORS:
        records = []
        for j in range(1, 5):
            body = (folder / f"f{m}_{j}.bin").read_bytes()
            if m == 1:
                assert body == old[j - 1], ("control mismatch", h, j)
            records.append(decode(h, j, body))
        dest = HERE / f"f{m}" / f"H{h}.csv"
        write(dest.with_suffix(".tmp"), records)
        dest.with_suffix(".tmp").replace(dest)
    return rows


def launch(h):
    start = time.monotonic()
    folder = HERE / "work" / f"H{h}"
    folder.mkdir(exist_ok=True)
    deck, hashes, n = check_deck(h)
    reference = CONTROL[h]["full_hbp_sha256"]
    key = f"{digest(HERE / 'probe')} {reference}\n" + "".join(
        f"{dg} {name}\n" for dg, name in hashes
    )
    manifest = folder / "verified"
    if manifest.exists():
        assert manifest.read_text() == key
        return time.monotonic() - start
    for marker in folder.glob("done_*"):
        marker.unlink()
    with (folder / "trace.log").open("wb") as log:
        sp.run(
            [HERE / "probe", "write-pass", deck],
            cwd=folder,
            stdout=sp.DEVNULL,
            stderr=log,
            check=True,
        )
    accepted(h, folder, n)
    manifest.write_text(key)
    return time.monotonic() - start


def log(*args):
    print(datetime.now().isoformat(timespec="seconds"), *args, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--workers", type=int, choices=range(1, 13), required=True)
    a.add_argument("hills", type=int, nargs="*")
    args = a.parse_args()
    for sub in ["work", "f1", "f4", "f16"]:
        (HERE / sub).mkdir(exist_ok=True)
    ranking = list(csv.DictReader((HERE / "rank.csv").open()))
    todo = list(
        dict.fromkeys(
            args.hills
            or [386, 98, 195]
            + [
                int(r["hill"])
                for r in sorted(ranking, key=lambda r: -float(r["full_elapsed_s"]))
            ]
        )
    )
    assert set(todo) <= set(range(1, 602))
    log(
        "model", digest(HERE / "probe"), "workers", args.workers, "requested", len(todo)
    )
    active = {}
    bad = []
    done = 0
    with ThreadPoolExecutor(args.workers) as pool:
        while todo or active:
            n = args.workers
            if (HERE / "workers").exists():
                n = int((HERE / "workers").read_text())
                assert 1 <= n <= args.workers
            if len(active) < n and todo:
                ready = set(CONTROL)
                for h in todo.copy():
                    if h in ready:
                        todo.remove(h)
                        active[pool.submit(launch, h)] = h
                    if len(active) == n:
                        break
            if not active:
                time.sleep(5)
                continue
            for f in wait(active, timeout=8, return_when=FIRST_COMPLETED).done:
                h = active.pop(f)
                try:
                    seconds = f.result()
                    done += 1
                    log("OK", h, round(seconds, 2), done, len(todo), len(active))
                except (
                    AssertionError,
                    OSError,
                    ValueError,
                    RuntimeError,
                    sp.SubprocessError,
                ) as exc:
                    bad.append(h)
                    log("FAILED", h, repr(exc))
            if len(bad) >= 3:
                log("repeated errors")
                break
    log("Complete", done, "failures", bad)
    if bad:
        sys.exit(1)
