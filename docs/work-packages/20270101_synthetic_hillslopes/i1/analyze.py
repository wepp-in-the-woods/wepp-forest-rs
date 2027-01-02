"""Audit I1 diagnostic records and prepare the report data. Use the project Python."""

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from run import jobs, key

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "i0"))
from cases import WIDTH
from pilot import tables


def same(a, b, atol=1e-8, rtol=1e-9):
    assert math.isclose(a, b, abs_tol=atol, rel_tol=rtol), (a, b)


def read(path, n, mode):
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
    for l in logs.splitlines():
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
                if n > 1 and d >= 7:
                    measures[(d, h, i)] = (z[1] * 1000, end, crit, splash, stations)
            else:
                assert det + dep + sed + load == 0
            active = None
    assert np.isfinite(hourly).all() and hourly.min() >= 0
    assert np.isfinite(budgets).all() and np.delete(budgets, 14, axis=2).min() >= 0
    if mode == "fixed":
        assert (hourly[:, :, :, 8] == 6).all()
    direct = hourly[:, :, :, 2]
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


root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
totals = []
metrics = []
daily_water = []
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
points = []
times = []
checks = []
compact = {}
for mode in ("trace", "fixed"):
    for args in jobs():
        id = key(*args)
        path = root / "cases" / mode / id
        g, w, c, k = args
        widths = WIDTH.get(w, [100])
        n = len(widths)
        label = "production" if mode == "trace" else "common"
        ident = label + "/" + id
        print(ident, flush=True)
        wall, user, system, rss = map(float, (path / "time").read_text().split())
        times.append(
            {
                "schedule": label,
                "case": id,
                "wall_s": wall,
                "cpu_s": round(user + system, 2),
                "rss_KiB": int(rss),
            }
        )
        D, H, E, M, A, water_err, class_err, balance = read(path / "log", n, mode)
        for d in range(6, 13):
            for i in range(n):
                daily_water.append(
                    dict(
                        schedule=label,
                        case=id,
                        day=d + 1,
                        section=i + 1,
                        **dict(zip(fields, D[d, i], strict=True)),
                    )
                )
        toe = pq.read_table(
            path / "out/interchange/H1.recharge.parquet", use_threads=False
        )
        classes = np.stack(toe["class_kg"].to_numpy())
        assert classes.shape == (366, 5) and classes.min() >= 0
        assert np.allclose(
            classes.sum(axis=1), toe["sediment_kg"].to_numpy(), atol=1e-8, rtol=1e-9
        )
        assert np.allclose(
            E[:, :, -1, 9:14].sum(axis=1), classes[:14], rtol=1e-9, atol=1e-8
        )
        water = H[:, :, :, 2] + H[:, :, :, 4]
        assert np.allclose(
            water[:, :, -1].sum(axis=1),
            toe["surface_m3"].to_numpy()[:14],
            atol=1e-7,
            rtol=1e-6,
        )
        segment = water[6:13, :, -1]
        residual = np.abs(M[:, 0] - M[:, 1] - M[:, 2]).max()
        same(residual, 0)
        checks.append(
            {
                "schedule": label,
                "case": id,
                "max_ledger_m3": balance,
                "link_m3": water_err,
                "link_class_kg": class_err,
                "station_balance_kg": residual,
            }
        )
        amount, gain, loss, load = segment.sum(), *M[6:13].sum(axis=0)
        totals.append(
            {
                "schedule": label,
                "case": id,
                "grade": g,
                "width": w,
                "cover": c,
                "storm": k,
                "water_m3": amount,
                "peak_m3_s": segment.max() / 3600,
                "peak_hour_from_jan7": int(segment.argmax())
                if segment.max() > 0
                else "",
                "gain_kg": gain,
                "loss_kg": loss,
                "outlet_kg": load,
            }
        )
        data = {"total": [amount, gain, loss, load, segment.max() / 3600], "rows": {}}
        compact[ident] = data
        if n == 1:
            continue
        for t in range(168):
            day, h = 7 + t // 24, t % 24
            for i, width in enumerate(widths):
                rain, entry, runoff, rock, back, arrival, lat, side, ex = H[
                    day - 1, h, i
                ]
                assert rock == 0
                prior, det, dep, sed = E[day - 1, h, i, :4]
                if not any((rain, entry, runoff, back, arrival, det, dep, sed)):
                    continue
                depth, stress, critical, splash, grid = A.get(
                    (day, h, i + 1), (None, None, None, None, [])
                )
                if runoff == 0:
                    depth = stress = None
                cap = grid[-1][1] if grid and runoff else None
                vals = [
                    runoff,
                    back,
                    arrival,
                    prior,
                    det,
                    dep,
                    sed,
                    depth,
                    stress,
                    critical,
                    cap,
                    splash,
                ]
                data["rows"][str(t * 6 + i)] = vals + [grid]
                metrics.append(
                    {
                        "schedule": label,
                        "case": id,
                        "day": day,
                        "hour": h,
                        "section": i + 1,
                        "end_m": 50 * (i + 1),
                        "width_m": width,
                        "ground_m3": rain,
                        "infiltration_m3": entry,
                        "exchanges": int(ex),
                        "direct_m3": runoff,
                        "return_m3": back,
                        "runon_m3": arrival,
                        "load_in_kg": prior,
                        "gain_kg": det,
                        "loss_kg": dep,
                        "out_kg": sed,
                        "rill_mm": depth,
                        "shear_Pa": stress,
                        "critical_Pa": critical,
                        "capacity_kg": cap,
                        "interrill_kg": splash,
                    }
                )
                for j, (mass, ability) in enumerate(grid):
                    points.append(
                        {
                            "schedule": label,
                            "case": id,
                            "day": day,
                            "hour": h,
                            "section": i + 1,
                            "station": j,
                            "distance_m": i * 50 + j / 2,
                            "load_kg": mass,
                            "capacity_kg": ability,
                        }
                    )
for fname, rows in [
    ("totals", totals),
    ("daily", daily_water),
    ("hourly", metrics),
    ("stations", points),
    ("timing", times),
    ("balances", checks),
]:
    tables(out / (fname + ".csv"), rows)
(out / "data.json").write_text(
    json.dumps(compact, separators=(",", ":"), allow_nan=False)
)
