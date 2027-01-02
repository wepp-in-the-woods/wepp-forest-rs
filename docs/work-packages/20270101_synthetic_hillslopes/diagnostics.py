"""Launch frozen histories and audit the synthetic hillslope scratch observers."""

import csv
import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

base = Path(__file__).resolve().parent / "i0"
sys.path.insert(0, str(base))
from cases import deck, matrix, weather, write
from pilot import manifest, sha


def launch(top, mode, names, reference_path=base / "hashes.csv"):
    spec = json.loads((base / "manifest.json").read_text())
    profiles = dict(matrix())
    reference = {r.pop("case"): r for r in csv.DictReader(reference_path.open())}
    assert mode in ("trace", "fixed")

    def run(id):
        name, k = id.rsplit("-", 1)
        p = top / "cases" / mode / id
        inputs = deck(**profiles[name])
        assert manifest(inputs) == spec["profiles"][name]
        inputs["p.cli"] = weather(k)
        assert sha(inputs["p.cli"].encode()) == spec["weather"][k]
        write(p, inputs)
        with (p / "log").open("w") as f:
            r = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "%e %U %S %M",
                    "-o",
                    "time",
                    top / mode,
                    "hillslopes",
                    "out",
                    "run.toml",
                    "--threads",
                    "1",
                ],
                cwd=p,
                stdout=f,
                stderr=f,
                check=False,
            )
        if r.returncode:
            print(id, (p / "log").read_text()[-250:], flush=True)
            return False
        if mode == "trace":
            assert {
                str(f.relative_to(p / "out")): sha(f.read_bytes())
                for f in (p / "out").rglob("*")
                if f.is_file()
            } == reference[id], id
        return True

    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(run, names))
    print(mode, sum(done), len(done))
    assert all(done)


def same(a, b, atol=1e-8, rtol=1e-9):
    assert math.isclose(a, b, abs_tol=atol, rel_tol=rtol), (a, b)


def read(path, n, mode, station_solve=None):
    hourly = np.full((14, 24, n, 9), np.nan)
    budgets = np.full((14, n, 17), np.nan)
    event = np.zeros((14, 24, n, 14))
    daily = np.full((14, 3), np.nan)
    measures = {}
    logs = path.read_text()
    checks = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        logs,
    )
    assert len(checks) == 5 and all(
        int(d) == 366 and abs(float(v)) <= float(b) for _, d, _, v, b in checks
    )
    active = None
    # Trace solves can continue through a long dry season on rock. Only the
    # first 14 days have the corresponding hourly and sediment ledgers.
    stop = logs.index("\nM,14,")
    for l in logs[: logs.index("\n", stop + 1)].splitlines():
        if l[:2] not in ("D,", "P,", "Z,", "R,", "V,", "E,", "M,", "H,"):
            continue
        tag, *v = l.split(",")
        if tag == "H":
            d, i, h = map(int, v[:3])
            hourly[d - 1, h, i] = v[3:]
        elif tag == "D":
            budgets[int(v[0]) - 1, int(v[1])] = v[2:]
        elif tag == "M":
            daily[int(v[0]) - 1] = v[1:]
        elif tag == "P":
            active = list(map(int, v))
            shear = []
            stations = []
            r = None
        elif tag == "Z" and active and r is None:
            shear.append(list(map(float, v)))
        elif tag == "R":
            assert active
            r = list(map(float, v))
        elif tag == "V":
            if active:
                stations.append(list(map(float, v)))
        elif tag == "E":
            d, i, h, idx, dt = map(int, v[:5])
            load, det, dep, sed, *rest = map(float, v[5:])
            assert min(load, det, dep, sed, *rest) >= 0
            same(load + det, dep + sed)
            same(sum(rest[:5]), load)
            same(sum(rest[5:10]), sed)
            event[d - 1, h, i - 1] += [load, det, dep, sed, *rest[:10]]
            if n > 1 or mode == "fixed":
                assert dt == 60
            if active:
                assert (
                    active == [d, i, h, idx, dt] and r and len(stations) == r[-1] == 101
                )
                _mean, end, crit, grade, last, _q, width, splash, _scale, _count = r
                vals = np.array(stations)
                assert np.isfinite(vals).all() and vals.min() >= 0
                change = np.diff(vals[:, 0])
                same(sum(change.clip(min=0)), det)
                same(-sum(change.clip(max=0)), dep)
                same(stations[-1][0], sed)
                same(stations[0][0], load)
                z = shear[0 if grade == last else 1]
                same(z[0], last)
                same(z[2], width)
                same(max(z[3], 1e-6), end)
                same(z[3], 9807 * math.sin(math.atan(z[0])) * z[4] * z[5] / z[6])
                if station_solve is not None and 7 <= d <= 13:
                    station_solve(d, h, i, idx, dt, vals, z[1] * 1000, end, crit)
                if (n > 1 or mode == "fixed") and d >= 7:
                    measures[(d, h, i)] = (z[1] * 1000, end, crit, splash, stations)
            else:
                assert det + dep + sed + load == 0
            active = None
    assert np.isfinite(hourly).all() and hourly.min() >= 0
    assert np.isfinite(budgets).all() and np.delete(budgets, 14, axis=2).min() >= 0
    if mode == "fixed":
        assert (hourly[:, :, :, 8] == 6).all()
    direct = hourly[:, :, :, 2] + hourly[:, :, :, 3]
    ret = hourly[:, :, :, 4]
    incoming = hourly[:, :, :, 5]
    expected = direct.reshape(-1, n).copy()
    expected[1:] += ret.reshape(-1, n)[:-1]
    water_error = np.abs(expected[:, :-1] - incoming.reshape(-1, n)[:, 1:]).max(
        initial=0
    )
    same(water_error, 0)
    class_error = np.abs(event[:, :, :-1, 9:14] - event[:, :, 1:, 4:9]).max(initial=0)
    same(class_error, 0)
    assert np.allclose(
        event[:, :, :, 1:3].sum(axis=(1, 2)), daily[:, :2], atol=1e-8, rtol=1e-9
    )
    assert np.allclose(
        event[:, :, -1, 3].sum(axis=1), daily[:, 2], atol=1e-8, rtol=1e-9
    )
    return (
        budgets,
        hourly,
        event,
        daily,
        measures,
        water_error,
        class_error,
        max(abs(float(v)) for _, _, _, v, _ in checks),
    )


fields = [
    "area_m2",
    "ground_m3",
    "infiltration_m3",
    "arrival_m3",
    "open_surface_m3",
    "close_surface_m3",
    "open_transit_m3",
    "close_transit_m3",
    "runoff_m3",
    "return_m3",
    "lateral_in_m3",
    "lateral_out_m3",
    "deep_m3",
    "tile_m3",
    "net_et_m3",
    "open_soil_m3",
    "close_soil_m3",
]


def outlet(path, H, E, M):
    toe = pq.read_table(path / "out/interchange/H1.recharge.parquet", use_threads=False)
    classes = np.stack(toe["class_kg"].to_numpy())
    assert classes.shape == (366, 5) and classes.min() >= 0
    assert np.allclose(
        classes.sum(axis=1), toe["sediment_kg"].to_numpy(), atol=1e-8, rtol=1e-9
    )
    assert np.allclose(
        E[:, :, -1, 9:14].sum(axis=1), classes[:14], rtol=1e-9, atol=1e-8
    )
    water = H[:, :, :, 2] + H[:, :, :, 3] + H[:, :, :, 4]
    assert np.allclose(
        water[:, :, -1].sum(axis=1),
        toe["surface_m3"].to_numpy()[:14],
        atol=1e-7,
        rtol=1e-6,
    )
    segment = water[6:13, :, -1]
    residual = np.abs(M[:, 0] - M[:, 1] - M[:, 2]).max()
    same(residual, 0)
    return segment, residual
