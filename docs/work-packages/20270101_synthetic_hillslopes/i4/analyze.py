"""Verify the two schedules before aggregating surface, soil and sediment records."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from run import jobs

study = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(study / "i0"))
from cases import RAIN
from pilot import tables

from diagnostics import fields, outlet, read, same

root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
profiles = {}
for row in csv.DictReader((study / "i0/profiles.csv").open()):
    profiles.setdefault(row["profile"], []).append(
        {k: (v if k in ("profile", "management") else float(v)) for k, v in row.items()}
    )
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
]


def analyze(pair):
    mode, case = pair
    name, storm = case.rsplit("-", 1)
    meta = profiles[name]
    n = len(meta)
    path = root / "cases" / mode / case
    keys = {"case": case, "schedule": "production" if mode == "trace" else "common"}
    spatial = np.zeros((n, 100, 2))
    local = []

    def observe(d, h, i, idx, dt, vals, depth, stress, critical):
        # Tally signed differences before combining multiple solves in an hour.
        change = np.diff(vals[:, 0])
        spatial[i - 1, :, 0] += change.clip(min=0)
        spatial[i - 1, :, 1] -= change.clip(max=0)
        local.append(
            {
                **keys,
                "day": d,
                "hour": h,
                "section": i,
                "offset_min": idx * dt,
                "duration_min": dt,
                "depth_mm": depth,
                "shear_pa": stress,
                "critical_pa": critical,
                "capacity_kg": vals[-1, 1],
            }
        )

    D, H, E, M, A, water_err, class_err, balance = read(path / "log", n, mode, observe)
    segment, residual = outlet(path, H, E, M)
    later = abs(H[:, :, :-1, 7] - H[:, :, 1:, 6]).max(initial=0)
    same(later, 0)
    direct = H[:, :, :, 2] + H[:, :, :, 3]
    np.testing.assert_allclose(
        D[:, :, 8], (direct + H[:, :, :, 4]).sum(1), rtol=1e-6, atol=1e-7
    )
    h = H[6:13].reshape(168, n, 9)
    e = E[6:13].reshape(168, n, 14)
    np.testing.assert_allclose(
        spatial.sum(1), e[:, :, 1:3].sum(0), rtol=1e-9, atol=1e-8
    )
    hydro = np.dstack(
        [
            h[:, :, 0] + h[:, :, 3],
            h[:, :, 1],
            h[:, :, 2] + h[:, :, 3],
            h[:, :, 4:8],
            e[:, :, :4],
        ]
    )
    stock = []
    geometry = set()
    for line in (path / "log").open():
        if line.startswith("G,"):
            _, idx, width, length, azimuth, elevation, top, bottom = line.split(",")
            geometry.add(int(idx))
            r = meta[int(idx)]
            same(float(width), r["width_m"])
            same(float(length), r["end_m"] - r["start_m"])
            same(float(elevation.removeprefix("Some(").removesuffix(")")), r["top_m"])
            same(float(top), r["grade_start"])
            same(float(bottom), r["grade_end"])
            assert float(azimuth) == 180
        if line.startswith("S,"):
            d, i, t, *v = line.split(",")[1:]
            mineral, water, room, cap, depth, ice, least = map(float, v)
            assert min(water, room, least) >= 0 and ice == 0
            if d == "7" and t == "6":
                r = meta[int(i)]
                same(mineral, 1 - r["rock_fraction"])
                same(cap, r["capacity_m3"])
                same(depth * 1000, r["prepared_mm"])
                stock.append((int(i), water, room))
        if line.startswith("M,14,"):
            break
    assert geometry == set(range(n))
    stock.sort()
    assert [i for i, _, _ in stock] == list(range(n))
    elem = pq.read_table(
        path / "out/interchange/H.element.parquet",
        columns=["ofe_id", "Cancov", "IntCov", "RilCov", "Keff", "Tcrit"],
        filters=[("julian", "=", 7)],
        use_threads=False,
    ).to_pylist()
    if elem:
        assert [v["ofe_id"] for v in elem] == list(range(1, n + 1))
    sections = []
    bins = []
    for i, r in enumerate(meta):
        a, width = r["area_m2"], r["width_m"]
        x = D[6:13, i]
        w = hydro[:, i].sum(0)
        surface_in = x[0, 4] + w[0] + w[4]
        surface_out = w[1] + w[2] + x[-1, 5]
        soil_in = x[0, 15] + w[1] + w[5]
        soil_out = w[6] + w[3] + x[:, 12:15].sum() + x[-1, 16]
        same(surface_in, surface_out, 1e-7, 1e-6)
        same(soil_in, soil_out, 1e-7, 1e-6)
        same(w[7] + w[8], w[9] + w[10])
        rainfall = sum(RAIN[storm]) * a / 1000
        sections.append(
            {
                **keys,
                "section": i + 1,
                "start_m": r["start_m"],
                "end_m": r["end_m"],
                "width_m": width,
                "management": r["management"],
                "rock_fraction": r["rock_fraction"],
                "capacity_m3": r["capacity_m3"],
                "opening_0600_m3": stock[i][1],
                "space_0600_m3": stock[i][2],
                "rain_m3": rainfall,
                "interception_m3": rainfall - w[0],
                **dict(zip(names, w, strict=True)),
                "surface_error_m3": surface_in - surface_out,
                "soil_error_m3": soil_in - soil_out,
                **{
                    k: elem[i][k] if elem else None
                    for k in ("Cancov", "IntCov", "RilCov", "Keff", "Tcrit")
                },
            }
        )
        length = (r["end_m"] - r["start_m"]) / 100
        if storm in ("C4", "C6"):
            for j, (gain, loss) in enumerate(spatial[i]):
                bins.append(
                    {
                        **keys,
                        "section": i + 1,
                        "start_m": r["start_m"] + j * length,
                        "end_m": r["start_m"] + (j + 1) * length,
                        "pickup_kg": gain,
                        "settled_kg": loss,
                        "pickup_kg_m": gain / length,
                        "settled_kg_m": loss / length,
                        "pickup_kg_m2": gain / length / width,
                        "settled_kg_m2": loss / length / width,
                    }
                )
    total = {
        **keys,
        "outlet_m3": segment.sum(),
        "peak_l_s": segment.max() / 3.6,
        "peak_hour": int(segment.argmax()) if segment.max() else None,
        "gain_kg": M[6:13, 0].sum(),
        "loss_kg": M[6:13, 1].sum(),
        "outlet_kg": M[6:13, 2].sum(),
        "to_middle_m3": h[:, 2, 5].sum() if n > 1 else None,
        "lower_in_m3": h[:, 4, 5].sum() if n > 1 else None,
        "lower_in_kg": e[:, 4, 0].sum() if n > 1 else None,
        "internal_return_m3": h[:, :-1, 4].sum() if n > 1 else None,
        "toe_return_m3": h[:, -1, 4].sum(),
        "rock_m3": h[:, -1, 3].sum(),
        "entry_m3": h[:, :, 1].sum(),
        "lateral_m3": h[:, -1, 7].sum(),
        "selected_hours": int((h[:, 0, 8] == 6).sum()),
    }
    for k in ["capacity_m3", "opening_0600_m3", "space_0600_m3", "interception_m3"]:
        total[k] = sum(s[k] for s in sections)
    assert np.isclose(sum(s["rain_m3"] for s in sections), 30 * sum(RAIN[storm]))
    times = []
    for label, f in [(keys["schedule"] + " trace", path / "time")] + (
        [("release", root / "stock" / case / "stock.time")] if mode == "trace" else []
    ):
        wall, user, system, rss = map(float, f.read_text().split())
        times.append(
            {
                "case": case,
                "build": label,
                "wall_s": wall,
                "cpu_s": round(user + system, 2),
                "max_kib": int(rss),
            }
        )
    audit = {
        **keys,
        "ledger_m3": balance,
        "first_soil_transfer_m3": H[0, 0, 2, 7] if n > 1 else None,
        "boundary_m3": water_err,
        "lateral_m3": later,
        "class_kg": class_err,
        "mass_kg": residual,
    }
    daily = [
        {
            **keys,
            "day": d + 1,
            "section": i + 1,
            **dict(zip(fields, D[d, i], strict=True)),
        }
        for d in range(6, 13)
        for i in range(n)
    ]
    classes = [
        {
            **keys,
            "day": d + 1,
            "section": i + 1,
            **{
                f"{side}_{k + 1}_kg": v
                for side, offset in [("in", 4), ("out", 9)]
                for k, v in enumerate(E[d, :, i, offset : offset + 5].sum(0))
            },
        }
        for d in range(6, 13)
        for i in range(n)
    ]
    hourly = []
    compact = []
    for t in range(168):
        d, j = 7 + t // 24, t % 24
        row = []
        for i in range(n):
            v = hydro[t, i].tolist()
            q = h[t, i + 1, 5] if i + 1 < n else segment.flat[t]
            depth = stress = critical = cap = None
            if (d, j, i + 1) in A and v[2] > 0:
                depth, stress, critical, _, stations = A[d, j, i + 1]
                cap = stations[-1][1]
            v.extend(
                [
                    q / 3.6,
                    q / 3.6 / meta[i]["width_m"],
                    depth,
                    stress,
                    critical,
                    cap,
                    int(h[t, i, 8]),
                ]
            )
            if name.startswith("convex-") and storm in ("C4", "C6") and t <= 15:
                hourly.append(
                    {
                        **keys,
                        "day": d,
                        "hour": j,
                        "section": i + 1,
                        **dict(zip(columns, v, strict=True)),
                    }
                )
            row.append(v)
        compact.append(row)
    return (
        {
            "totals": [total],
            "sections": sections,
            "daily": daily,
            "classes": classes,
            "profiles": bins,
            "balances": [audit],
            "timing": times,
            "hourly": hourly,
            "solves": local,
        },
        [compact, spatial.tolist()],
        hydro,
    )


columns = names + [
    "crossing_l_s",
    "crossing_l_s_m",
    "depth_mm",
    "shear_pa",
    "critical_pa",
    "capacity_kg",
    "exchanges",
]


def main():
    rows = {}
    data = {}
    originals = {}
    diffs = []
    with ProcessPoolExecutor(6) as pool:
        for result, record, hydro in pool.map(
            analyze, [(m, c) for m in ("trace", "fixed") for c in jobs]
        ):
            total = result["totals"][0]
            case = total["case"]
            key = total["schedule"] + "/" + case
            print(key, flush=True)
            for k, v in result.items():
                rows.setdefault(k, []).extend(v)
            data[key] = record
            if total["schedule"] == "production":
                originals[case] = hydro
            else:
                prod = originals.pop(case)
                for idx, label in enumerate(names):
                    delta = hydro[:, :, idx] - prod[:, :, idx]
                    t, i = np.unravel_index(abs(delta).argmax(), delta.shape)
                    diffs.append(
                        {
                            "case": case,
                            "quantity": label,
                            "day": 7 + t // 24,
                            "hour": t % 24,
                            "section": i + 1,
                            "production": prod[t, i, idx],
                            "common": hydro[t, i, idx],
                            "difference": delta[t, i],
                        }
                    )
    # The four wet histories differ only after the opening stocks.
    openings = {}
    for r in rows["sections"]:
        name, storm = r["case"].rsplit("-", 1)
        key = (name, r["schedule"], r["section"], storm in ("C1", "C2"))
        value = (r["opening_0600_m3"], r["space_0600_m3"])
        assert openings.setdefault(key, value) == value, key
    for name, records in {**rows, "differences": diffs}.items():
        tables(out / (name + ".csv"), records)
    (out / "data.json").write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False)
    )


if __name__ == "__main__":
    main()
