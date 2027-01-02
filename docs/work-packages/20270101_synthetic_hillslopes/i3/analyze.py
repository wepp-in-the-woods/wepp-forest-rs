"""Reconcile rock, soil, surface and five-class transfers before drawing I3."""

import base64
import csv
import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from run import jobs, study

sys.path.insert(0, str(study / "i0"))
from cases import RAIN
from pilot import tables

from diagnostics import fields, outlet, read, same

root = Path(sys.argv[1])
output = root / "results"
output.mkdir(exist_ok=True)
profiles = {}
for row in csv.DictReader((study / "i0/profiles.csv").open()):
    profiles.setdefault(row["profile"], []).append(row)
pilot = {r["case"]: r for r in csv.DictReader((study / "i0/checks.csv").open())}
names = [
    "ground_m3",
    "entry_m3",
    "direct_m3",
    "return_m3",
    "arrival_m3",
    "lateral_in_m3",
    "lateral_out_m3",
    "load_in_kg",
    "pickup_kg",
    "settled_kg",
    "load_out_kg",
    "depth_mm",
    "stress_pa",
    "critical_pa",
    "capacity_kg",
    "previous_return_m3",
]


def pack(value):
    payload = json.dumps(value, separators=(",", ":"), allow_nan=False)
    return base64.b64encode(zlib.compress(payload.encode())).decode()


def analyze(pair):
    mode, case = pair
    name, storm = case.rsplit("-", 1)
    meta = profiles[name]
    prod = mode == "trace"
    keys = {"case": case, "schedule": "production" if prod else "common"}
    path = root / "cases" / mode / case
    D, H, E, M, A, water_err, class_err, balance = read(path / "log", 6, mode)
    segment, residual = outlet(path, H, E, M)
    lateral_error = np.abs(H[:, :, :-1, 7] - H[:, :, 1:, 6]).max()
    same(lateral_error, 0)
    direct = H[:, :, :, 2] + H[:, :, :, 3]
    assert np.allclose(
        D[:, :, 8], (direct + H[:, :, :, 4]).sum(axis=1), atol=1e-7, rtol=1e-6
    )
    h = H[6:13].reshape(168, 6, 9)
    e = E[6:13].reshape(168, 6, 14)
    ground = h[:, :, 0] + h[:, :, 3]
    lag = np.zeros_like(ground)
    lag[:, 1:] = H.reshape(-1, 6, 9)[143:311, :-1, 4]
    hydro = np.dstack(
        (ground, h[:, :, 1], h[:, :, 2] + h[:, :, 3], h[:, :, 4:8], e[:, :, :4])
    )
    # Split each station change by sign before summing across hours.
    spatial = np.zeros((6, 100, 2))
    detail = {}
    worked = name in ("straight-equal-RBB", "straight-equal-RBF") and storm in (
        "C4",
        "C6",
    )
    hourly = []
    grid_rows = []
    hours = []
    for t in range(168):
        day, hour = 7 + t // 24, t % 24
        for i in range(6):
            values = hydro[t, i].tolist()
            depth = stress = critical = cap = None
            if (day, hour, i + 1) in A:
                depth, stress, critical, _, grid = A[day, hour, i + 1]
                if values[2] > 0:
                    cap = grid[-1][1]
                else:
                    depth = stress = None
                # Include dry deposition and intervals whose incoming load passes through.
                if any(values[7:11]):
                    mass = np.array(grid)[:, 0]
                    delta = np.diff(mass)
                    gross = np.column_stack((delta.clip(min=0), -delta.clip(max=0)))
                    spatial[i] += gross
                    if prod:
                        detail[6 * t + i] = mass.tolist()
            values.extend([depth, stress, critical, cap, lag[t, i]])
            if prod:
                hours.append(values)
            if worked:
                hourly.append(
                    {
                        **keys,
                        "day": day,
                        "hour": hour,
                        "section": i + 1,
                        **dict(zip(names, values, strict=True)),
                    }
                )
    assert np.allclose(
        spatial.sum(axis=1), e[:, :, 1:3].sum(axis=0), atol=1e-8, rtol=1e-9
    )
    elem = pq.read_table(
        path / "out/interchange/H.element.parquet",
        columns=["julian", "ofe_id", "Cancov", "IntCov", "RilCov", "Keff", "Tcrit"],
        filters=[("julian", "=", 7)],
        use_threads=False,
    ).to_pylist()
    if not elem:
        elem = [
            dict.fromkeys(("Cancov", "IntCov", "RilCov", "Keff", "Tcrit")) for _ in meta
        ]
    else:
        assert [r["ofe_id"] for r in elem] == list(range(1, 7))
    sections = []
    for i, r in enumerate(meta):
        a = float(r["area_m2"])
        width = float(r["width_m"])
        rainfall = sum(RAIN[storm]) * a / 1000
        w = hydro[:, i].sum(axis=0)
        x = D[6:13, i]
        # Surface storage covers direct flow. Transit belongs to the receiver.
        surface_change = x[-1, 5] - x[0, 4]
        soil_change = x[-1, 16] - x[0, 15]
        surface_err = w[0] + w[4] - w[1] - w[2] - surface_change
        soil_err = w[1] + w[5] - w[6] - w[3] - x[:, 12:15].sum() - soil_change
        assert np.isclose(
            w[0] + w[4], w[1] + w[2] + surface_change, rtol=1e-6, atol=1e-7
        ), (case, i, surface_err)
        assert np.isclose(
            w[1] + w[5],
            w[6] + w[3] + x[:, 12:15].sum() + soil_change,
            rtol=1e-6,
            atol=1e-7,
        ), (case, i, soil_err)
        q = hydro[:, i + 1, 4] if i < 5 else segment
        sections.append(
            {
                **keys,
                "section": i + 1,
                "width_m": width,
                "management": r["management"],
                "rock_fraction": float(r["rock_fraction"]),
                "rain_m3": rainfall,
                "interception_m3": rainfall - w[0],
                **dict(zip(names[:11], w, strict=True)),
                "crossing_m3": q.sum(),
                "peak_hour": int(q.argmax()) if q.max() else None,
                "peak_l_s": q.max() / 3.6,
                "peak_l_s_per_m": q.max() / 3.6 / width,
                "soil_start_m3": x[0, 15],
                "soil_end_m3": x[-1, 16],
                "surface_start_m3": x[0, 4],
                "surface_end_m3": x[-1, 5],
                "transit_start_m3": x[0, 6],
                "transit_end_m3": x[-1, 7],
                "bottom_m3": x[:, 12].sum(),
                "tile_m3": x[:, 13].sum(),
                "net_et_m3": x[:, 14].sum(),
                "surface_error_m3": surface_err,
                "soil_error_m3": soil_err,
                "canopy_pct": elem[i]["Cancov"],
                "interrill_cover_pct": elem[i]["IntCov"],
                "rill_cover_pct": elem[i]["RilCov"],
                "effective_k_mm_h": elem[i]["Keff"],
                "threshold_pa": elem[i]["Tcrit"],
            }
        )
        if worked and prod:
            for j, (gain, loss) in enumerate(spatial[i]):
                grid_rows.append(
                    {
                        "case": case,
                        "section": i + 1,
                        "start_m": 50 * i + j / 2,
                        "end_m": 50 * i + (j + 1) / 2,
                        "pickup_kg": gain,
                        "settled_kg": loss,
                        "pickup_kg_m": gain * 2,
                        "settled_kg_m": loss * 2,
                        "pickup_kg_m2": gain * 2 / width,
                        "settled_kg_m2": loss * 2 / width,
                    }
                )
    total = {
        **keys,
        "outlet_m3": segment.sum(),
        "return_m3": h[:, :, 4].sum(),
        "peak_hour": int(segment.argmax()) if segment.max() else None,
        "peak_l_s": segment.max() / 3.6,
        "gain_kg": M[6:13, 0].sum(),
        "loss_kg": M[6:13, 1].sum(),
        "outlet_kg": M[6:13, 2].sum(),
        "to_middle_m3": h[:, 2, 5].sum(),
        "to_lower_m3": h[:, 4, 5].sum(),
        "to_lower_kg": e[:, 4, 0].sum(),
        "lower_pickup_kg": e[:, 4:, 1].sum(),
        "lower_settled_kg": e[:, 4:, 2].sum(),
        "lateral_toe_m3": h[:, -1, 7].sum(),
        "soil_start_m3": D[6, :, 15].sum(),
        "soil_end_m3": D[12, :, 16].sum(),
    }
    if prod:
        for k in (total.keys() & pilot[case].keys()) - {"case"}:
            same(total[k], float(pilot[case][k]))
    wall, user, system, rss = map(float, (path / "time").read_text().split())
    timing = {
        **keys,
        "wall_s": wall,
        "cpu_s": round(user + system, 2),
        "max_kib": int(rss),
    }
    audit = {
        **keys,
        "ledger_m3": balance,
        "surface_link_m3": water_err,
        "lateral_link_m3": lateral_error,
        "class_link_kg": class_err,
        "sediment_kg": residual,
    }
    row = (
        {
            "total": total,
            "sections": sections,
            "payload": pack([hours, spatial.tolist(), detail]),
        }
        if prod
        else None
    )
    daily = [
        {
            **keys,
            "day": d + 1,
            "section": i + 1,
            **dict(zip(fields, D[d, i], strict=True)),
        }
        for d in range(6, 13)
        for i in range(6)
    ]
    classes = [
        {
            **keys,
            "day": d + 1,
            "section": i + 1,
            **{
                f"{end}_{k + 1}_kg": x
                for end, offset in [("in", 4), ("out", 9)]
                for k, x in enumerate(E[d, :, i, offset : offset + 5].sum(axis=0))
            },
        }
        for d in range(6, 13)
        for i in range(6)
        if E[d, :, i, :4].any()
    ]
    audit["jan1_00_lateral_at_200_m3"] = H[0, 0, 4, 6]
    return (
        total,
        sections,
        hourly,
        grid_rows,
        timing,
        audit,
        row,
        daily,
        classes,
        np.dstack([hydro[:, :, 4], e[:, :, 1:4]]),
    )


def main():
    totals, sections, hourly, points, timing, balances = [], [], [], [], [], []
    data = {}
    flows = {}
    daily, classes, diffs = [], [], []
    with ProcessPoolExecutor(5) as pool:
        for res in pool.map(
            analyze, [(mode, c) for mode in ("trace", "fixed") for c in jobs()]
        ):
            t, s, h, g, tm, ch, row, days, particles, flux = res
            print(t["schedule"], t["case"], flush=True)
            totals.append(t)
            sections.extend(s)
            hourly.extend(h)
            points.extend(g)
            timing.append(tm)
            balances.append(ch)
            daily.extend(days)
            classes.extend(particles)
            case = t["case"]
            if row:
                data[case] = row
                flows[case] = flux
            else:
                prod = flows.pop(case)
                for j, label in enumerate(
                    ("surface_in_m3", "pickup_kg", "settled_kg", "load_out_kg")
                ):
                    delta = flux[:, :, j] - prod[:, :, j]
                    h, i = np.unravel_index(abs(delta).argmax(), delta.shape)
                    diffs.append(
                        {
                            "case": case,
                            "measure": label,
                            "day": 7 + h // 24,
                            "hour": h % 24,
                            "section": i + 1,
                            "production": prod[h, i, j],
                            "common": flux[h, i, j],
                            "change": delta[h, i],
                        }
                    )
    for name, rows in [
        ("daily", daily),
        ("classes", classes),
        ("differences", diffs),
        ("totals", totals),
        ("sections", sections),
        ("hourly", hourly),
        ("profiles", points),
        ("timing", timing),
        ("balances", balances),
    ]:
        tables(output / (name + ".csv"), rows)
    (output / "data.json").write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False)
    )


if __name__ == "__main__":
    main()
