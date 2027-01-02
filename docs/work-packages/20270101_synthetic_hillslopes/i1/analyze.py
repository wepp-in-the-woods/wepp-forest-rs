"""Audit I1 diagnostic records and prepare the report data. Use the project Python."""

import json
import sys
from pathlib import Path

from run import jobs, key

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "i0"))
from cases import WIDTH
from pilot import tables

from diagnostics import fields, outlet, read

root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
totals = []
metrics = []
daily_water = []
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
        segment, residual = outlet(path, H, E, M)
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
