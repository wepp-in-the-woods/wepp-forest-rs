"""Validate traces against the I3 records and export the exchange experiment."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from run import base, jobs, rain, schedules, study

sys.path.insert(0, str(study))
from pilot import tables

from diagnostics import outlet, read, same

root = Path(sys.argv[1]).resolve()
reference = {
    (r["case"], r["schedule"]): r
    for r in csv.DictReader((study / "i3/totals.csv").open())
}


def audit(pair):
    case, mode = pair
    path = root / "runs" / case / mode
    cfg = schedules[mode]
    assert tuple(map(int, (path / "experiment").read_text().split())) == cfg
    ident = {"case": case, "schedule": mode}
    d, h, e, m, a, link, particles, balance = read(path / "log", 6, "trace")
    surface, residual = outlet(path, h, e, m)
    lateral = abs(h[:, :, :-1, 7] - h[:, :, 1:, 6]).max()
    same(lateral, 0)
    assert (h[:, :, :, 8] == h[:, :, :1, 8]).all()
    exchanges = h[:, :, 0, 8].reshape(-1)
    for t, n in enumerate(exchanges):
        expected = cfg[2] if cfg[0] <= t < cfg[1] else cfg[3]
        assert n == expected if expected else n in (1, 6)
    # Integrate the two sides of the first 14 daily water balances separately.
    s = h[:, :, :, 0] + h[:, :, :, 5] - h[:, :, :, 1] - h[:, :, :, 2]
    ds = d[:, :, 5] - d[:, :, 4]
    sub = h[:, :, :, 1] + h[:, :, :, 6] - h[:, :, :, 7] - h[:, :, :, 4]
    net = sub.sum(axis=1) - d[:, :, 12:15].sum(axis=2)
    dw = d[:, :, 16] - d[:, :, 15]
    for delta, actual, scale in [
        (ds, s.sum(axis=1), h[:, :, :, 0] + h[:, :, :, 5]),
        (dw, net, h[:, :, :, 1] + h[:, :, :, 6]),
    ]:
        assert np.allclose(
            actual, delta, atol=1e-7 + 1e-6 * (scale.sum(axis=1) + abs(delta)), rtol=0
        ), (case, mode, abs(actual - delta).max())
    # Verify the surface intervals against the independently accumulated hourly
    # observations. Rock sends its own rain directly to the next section.
    faces = cfg[5]
    bins = np.full((7, faces, 6, 6), np.nan)
    after = np.full((7, faces, 6), np.nan)
    at6 = np.full(6, np.nan)
    space = {}
    clock = {}
    with (path / "log").open() as log:
        for line in log:
            if line.startswith("M,7,"):
                break
            if line.startswith("B,"):
                _, hr, j, i, n, *values = line.split(",")
                assert int(n) == faces
                bins[int(hr) - 6, int(j), int(i)] = values
            if line.startswith("T,"):
                _, hr, i, _supplied, v, *_ = line.split(",")
                clock[hr, i] = float(v)
            if line.startswith("X,"):
                _, hr, j, i, v = line.split(",")
                after[int(hr) - 6, int(j), int(i)] = v
                space[int(hr), int(j), int(i)] = clock[hr, i]
                if int(j) + 1 == faces or cfg[6] & (1 << int(i)):
                    same(float(v), clock[hr, i])
            if line.startswith("S,7,"):
                _, _, i, hr, _share, water, *_ = line.split(",")
                if hr == "6":
                    at6[int(i)] = float(water)
    assert np.isfinite(bins).all() and np.isfinite(at6).all()
    assert np.isclose(
        bins[:, :, :, 0] - bins[:, :, :, 3], bins[:, :, :, 5], atol=1e-8, rtol=1e-9
    ).all()
    x = h[6, 6:13]
    obs = bins.sum(axis=1)
    for j, z in [
        (1, x[:, :, 0] + x[:, :, 3]),
        (2, x[:, :, 5]),
        (3, x[:, :, 1]),
        (4, x[:, :, 2]),
    ]:
        assert np.allclose(obs[:, :, j], z, atol=1.0e-7, rtol=1.0e-6), (
            case,
            mode,
            j,
            abs(obs[:, :, j] - z).max(),
        )
    assert (np.isfinite(after).sum(axis=1) == x[:, :, 8]).all()
    remaining = np.where(np.isnan(after), bins[:, :, :, 5], after)
    same(abs(remaining[:, :-1] - bins[:, 1:, :, 0]).max(), 0)
    same(abs(remaining[:-1, -1] - bins[1:, 0, :, 0]).max(), 0)
    hours = []
    intervals = []
    for k, hr in enumerate(range(6, 13)):
        n = int(x[k, 0, 8])
        internal = (
            cfg[4] if cfg[0] <= 144 + hr < cfg[1] and cfg[4] else (8 if n == 1 else 12)
        )
        for i in range(6):
            keys = {**ident, "hour": hr, "section": i + 1}
            if (
                case == base
                and i >= 2
                and mode
                in (
                    "hour",
                    "hour12",
                    "storm30",
                    "storm20",
                    "storm10",
                    "delay",
                    "peak10",
                    "peakDelay",
                    "peakFollow",
                    "adaptive",
                    "five",
                    "one",
                )
            ):
                for j, row in enumerate(bins[k, :, i]):
                    intervals.append(
                        {
                            **keys,
                            "start_second": j * 3600 // faces,
                            "duration_s": 3600 // faces,
                            **dict(
                                zip(
                                    [
                                        "available_m3",
                                        "rain_m3",
                                        "arrival_m3",
                                        "entry_m3",
                                        "direct_m3",
                                        "remaining_m3",
                                    ],
                                    row,
                                    strict=True,
                                )
                            ),
                            "exchange": int(np.isfinite(after[k, j, i])),
                            "next_available_m3": remaining[k, j, i],
                            "updated_soil_space_m3": space.get((hr, j, i)),
                        }
                    )
            depth, stress, crit, cap = None, None, None, None
            if (7, hr, i + 1) in a and x[k, i, 2] > 0:
                depth, stress, crit, _, stations = a[7, hr, i + 1]
                cap = stations[-1][1]
            hours.append(
                {
                    **keys,
                    "surface_steps": faces,
                    "exchanges": n,
                    "soil_steps": internal,
                    "available_m3": bins[k, 0, i, 0],
                    "entry_m3": x[k, i, 1],
                    "inflow_m3": x[k, i, 5],
                    "rain_m3": obs[k, i, 1],
                    "direct_m3": x[k, i, 2] + x[k, i, 3],
                    "surface_gain_m3": s[6, hr, i],
                    "return_m3": x[k, i, 4],
                    "soil_in_m3": x[k, i, 6],
                    "soil_out_m3": x[k, i, 7],
                    **dict(
                        zip(
                            ["load_in_kg", "pickup_kg", "deposition_kg", "load_out_kg"],
                            e[6, hr, i, :4],
                            strict=True,
                        )
                    ),
                    "rill_mm": depth,
                    "stress_pa": stress,
                    "critical_pa": crit,
                    "capacity_kg": cap,
                }
            )
    week = e[6:13]
    total = {
        **ident,
        "soil_at_06_m3": at6.sum(),
        "surface_to_lower_m3": h[6:13, :, 4, 5].sum(),
        "lower_entry_m3": h[6:13, :, 4:, 1].sum(),
        "outlet_m3": surface.sum(),
        "peak_l_s": surface.max() / 3.6,
        "peak_hour_from_jan7": int(surface.argmax()) if surface.max() else None,
        "return_m3": h[6:13, :, :, 4].sum(),
        "lateral_toe_m3": h[6:13, :, 5, 7].sum(),
        "gain_kg": m[6:13, 0].sum(),
        "loss_kg": m[6:13, 1].sum(),
        "outlet_kg": m[6:13, 2].sum(),
        "to_lower_kg": week[:, :, 4, 0].sum(),
        "lower_pickup_kg": week[:, :, 4:, 1].sum(),
        "lower_settled_kg": week[:, :, 4:, 2].sum(),
    }
    same(
        total["to_lower_kg"] + total["lower_pickup_kg"],
        total["outlet_kg"] + total["lower_settled_kg"],
    )
    if mode == "ten" or mode == "hour":
        old = reference[case, "common" if mode == "ten" else "production"]
        for key in total.keys() & old.keys() - {
            "case",
            "schedule",
            "peak_hour_from_jan7",
        }:
            same(total[key], float(old[key]))
    wall, user, system, rss = map(float, (path / "time").read_text().split())
    check = {
        **ident,
        "ledger_m3": balance,
        "surface_link_m3": link,
        "lateral_link_m3": lateral,
        "class_link_kg": particles,
        "daily_sediment_kg": residual,
        "section_surface_m3": abs(s.sum(axis=1) - ds).max(),
        "section_soil_m3": abs(net - dw).max(),
    }
    time = {
        **ident,
        "wall_s": wall,
        "cpu_s": round(user + system, 2),
        "rss_kib": int(rss),
    }
    return (
        total,
        hours,
        intervals,
        check,
        time,
        (at6, d[:6], h[:6, :, :, :8], h[6, :6, :, :8], e[:6]),
    )


def main():
    totals, hours, intervals, checks, times = [], [], [], [], []
    start = {}
    with ProcessPoolExecutor(6) as pool:
        for t, h, b, c, v, history in pool.map(audit, jobs()):
            case, name = t["case"], t["schedule"]
            if name == "hour":
                start[case] = history
            rule = schedules[name]
            if rule[0] >= rain and rule[3] == 1:
                key = (case, rule[5])
                matched = start.setdefault(key, history)
                assert all(
                    np.array_equal(a, b) for a, b in zip(matched, history, strict=True)
                ), (case, name)
                fixed = start[case]
                assert all(np.array_equal(fixed[i], history[i]) for i in (1, 2, 4))
                c["prior_hours_max_difference_m3"] = abs(fixed[3] - history[3]).max()
                c["opening_max_difference_m3"] = abs(fixed[0] - history[0]).max()
            else:
                c["prior_hours_max_difference_m3"] = None
                c["opening_max_difference_m3"] = None
            totals.append(t)
            hours.extend(h)
            intervals.extend(b)
            checks.append(c)
            times.append(v)
            print(case, name, flush=True)
    cfg = [
        {
            "schedule": k,
            **dict(
                zip(
                    [
                        "start_hour",
                        "stop_hour",
                        "exchanges",
                        "outside_exchanges",
                        "soil_steps",
                        "surface_steps_day7",
                        "feedback_mask",
                        "compensated_sum",
                    ],
                    v,
                    strict=True,
                )
            ),
        }
        for k, v in schedules.items()
    ]
    out = root / "results"
    out.mkdir(exist_ok=True)
    for stem, data in [
        ("schedules", cfg),
        ("totals", totals),
        ("hourly", hours),
        ("intervals", intervals),
        ("balances", checks),
        ("timing", times),
    ]:
        tables(out / (stem + ".csv"), data)


if __name__ == "__main__":
    main()
