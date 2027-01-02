"""Audit the two schedules and write I2 water histories. Use the project Python."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from run import jobs, study

sys.path.insert(0, str(study / "i0"))
from pilot import tables

from diagnostics import fields, outlet, read, same

root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
profiles = {}
for r in csv.DictReader((study / "i0/profiles.csv").open()):
    profiles.setdefault(r["profile"], []).append(
        [float(r[k]) for k in ("width_m", "depth_mm", "capacity_m3")]
    )
reference = {r["case"]: r for r in csv.DictReader((study / "i0/checks.csv").open())}
daily = []
totals = []
layers = []
checks = []
worked = []
timing = []
data = {}
opening = {}
# Hourly records use start-of-hour stocks. The next midnight includes the final
# exchange, evaporation, plant water use and end-of-day accounting.
columns = [
    "room_m3",
    "closing_room_m3",
    "ground_m3",
    "infiltration_m3",
    "direct_m3",
    "return_m3",
    "arrival_m3",
    "lateral_in_m3",
    "lateral_out_m3",
    "upstream_return_m3",
]


def stocks(log, n, name, record_layers):
    s = np.full((14, 24, n, 7), np.nan)
    b = np.full((14, n, 4), np.nan)
    for line in log.read_text().splitlines():
        if line.startswith("S,"):
            _, d, i, h, *values = line.split(",")
            s[int(d) - 1, int(h), int(i)] = values
        elif line.startswith("B,"):
            _, d, i, *values, method = line.split(",")
            assert method == "true"
            b[int(d) - 1, int(i)] = values
        elif record_layers and line.startswith("L,"):
            _, i, j, dz, wp, ul, ks, lat, rock = line.split(",")
            layers.append(
                {
                    "profile": name,
                    "section": int(i) + 1,
                    "layer": int(j) + 1,
                    "thickness_mm": float(dz) * 1000,
                    "wilting_fraction": wp,
                    "upper_limit_m": ul,
                    "vertical_mm_h": float(ks) * 3600000,
                    "lateral_mm_h": float(lat) * 3600000,
                    "fragment_fraction": rock,
                }
            )
    assert np.isfinite(b).all() and np.isfinite(s[:, 0]).all()
    week = s[6:13].reshape(-1, n, 7)
    assert np.isfinite(week).all() and week.min() >= 0 and (week[:, :, 5:] == 0).all()
    assert np.allclose(
        b[:, :, 1] - b[:, :, 0], b[:, :, 2] - b[:, :, 3], atol=1e-8, rtol=1e-9
    )
    return np.concatenate((week, s[13, :1])), b


def analyze(name, storm, mode):
    full = name + "-" + storm
    path = root / "cases" / mode / full
    shape = profiles[name]
    n = len(shape)
    prod = mode == "trace"
    keys = {"schedule": "production" if prod else "common", "case": full}
    D, H, E, M, _, water_err, class_err, balance = read(path / "log", n, mode)
    S, B = stocks(path / "log", n, name, prod and storm == "C1")
    segment, mass_err = outlet(path, H, E, M)
    assert np.allclose(S[:, :, 3], np.array(shape)[:, 2], atol=1e-8, rtol=1e-9)
    assert np.allclose(S[::24, :, 1], D[6:14, :, 15], atol=1e-8, rtol=1e-9)
    initial = S[6].tolist()
    assert opening.setdefault((mode, name, storm in ("C1", "C2")), initial) == initial
    h = H[6:13].reshape(-1, n, 9)
    assert not h[:, :, 3].any()
    lateral_error = np.abs(H[:, :, :-1, 7] - H[:, :, 1:, 6]).max(initial=0)
    same(lateral_error, 0)
    incoming = np.zeros_like(h[:, :, 4])
    incoming[:, 1:] = H.reshape(-1, n, 9)[143:311, :-1, 4]
    values = np.dstack(
        (S[:-1, :, 2], S[1:, :, 2], h[:, :, [0, 1, 2, 4, 5, 6, 7]], incoming)
    )
    for d in range(6, 13):
        for i in range(n):
            before, after, litter, evaporated = B[d, i]
            daily.append(
                {
                    **keys,
                    "day": d + 1,
                    "section": i + 1,
                    **dict(zip(fields, D[d, i], strict=True)),
                    "residue_m3": litter,
                    "evaporation_m3": evaporated,
                    "soil_change_at_evap_m3": after - before,
                }
            )
    returns = h[:, :, 4]
    peak = segment.max()
    events = np.argwhere(returns > 0)
    start, section = map(int, events[0]) if events.size else (None, None)
    total = {
        **keys,
        "capacity_m3": S[6, :, 3].sum(),
        "opening_m3": S[6, :, 1].sum(),
        "room_m3": S[6, :, 2].sum(),
        "toe_room_m3": S[6, -1, 2],
        "first_return_hour": start,
        "first_section": None if section is None else section + 1,
        "internal_return_m3": returns[:, :-1].sum(),
        "toe_return_m3": returns[:, -1].sum(),
        "return_m3": returns.sum(),
        "toe_direct_m3": h[:, -1, 2].sum(),
        "outlet_m3": segment.sum(),
        "peak_hour": int(segment.argmax()) if peak else None,
        "peak_m3": peak,
        "lateral_out_m3": h[:, -1, 7].sum(),
        "bottom_m3": D[6:13, :, 12].sum(),
        "closing_soil_m3": S[-1, :, 1].sum(),
        "closing_surface_m3": D[12, :, 5].sum(),
        "transit_m3": D[12, :, 7].sum(),
        "gain_kg": M[6:13, 0].sum(),
        "loss_kg": M[6:13, 1].sum(),
        "outlet_kg": M[6:13, 2].sum(),
    }
    if prod:
        for field in total.keys() & reference[full].keys() - {"case"}:
            same(total[field], float(reference[full][field]))
        if name in ("straight-equal-FFF", "straight-equal-shallow") and storm in (
            "C3",
            "C5",
        ):
            for t, row in enumerate(values):
                for i, x in enumerate(row):
                    worked.append(
                        {
                            "case": full,
                            "day": 7 + t // 24,
                            "hour": t % 24,
                            "section": i + 1,
                            **dict(zip(columns, x, strict=True)),
                        }
                    )
        data[full] = {"shape": shape, "total": total, "hours": values.tolist()}
    totals.append(total)
    checks.append(
        {
            **keys,
            "ledger_m3": balance,
            "surface_link_m3": water_err,
            "soil_link_m3": lateral_error,
            "class_link_kg": class_err,
            "mass_kg": mass_err,
        }
    )
    wall, user, system, rss = map(float, (path / "time").read_text().split())
    timing.append(
        {**keys, "wall_s": wall, "cpu_s": round(user + system, 2), "max_kib": int(rss)}
    )


for mode in ("trace", "fixed"):
    for name, storm in jobs():
        print(mode, name, storm, flush=True)
        analyze(name, storm, mode)
for stem, rows in [
    ("totals", totals),
    ("daily", daily),
    ("hourly", worked),
    ("layers", layers),
    ("timing", timing),
    ("balances", checks),
]:
    tables(out / (stem + ".csv"), rows)
(out / "data.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
