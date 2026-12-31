"""Independent component, source, timing and storage checks after all runs."""

import csv
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

root, frozen = map(Path, sys.argv[1:])
study = Path(__file__).resolve().parent
spec = study.parent / "gw2"
ids = json.loads((spec / "ids.json").read_text())
tables = json.loads((spec / "interfaces.json").read_text())["tables"]
types = {
    "f64": pa.float64(),
    "u32": pa.uint32(),
    "bool": pa.bool_(),
    "date32": pa.date32(),
    "f64[5]": pa.list_(pa.field("element", pa.float64(), False), 5),
}
eps = np.finfo(float).eps


def read(folder, role):
    table = tables[role]
    rows = pq.read_table(folder / "interchange" / table["file"])
    expected = pa.schema(
        [
            pa.field(k, types[t.rstrip("?")], t.endswith("?"))
            for k, t in table["fields"]
        ],
        metadata={"schema": ids[role]},
    )
    assert rows.schema.equals(expected, check_metadata=True), rows.schema
    arr = {}
    for k, t in table["fields"]:
        x = rows[k].combine_chunks()
        if not t.endswith("?"):
            assert not x.null_count
        arr[k] = (
            x.values.to_numpy().reshape(-1, 5)
            if t == "f64[5]"
            else x.to_numpy(zero_copy_only=False)
        )
    return arr


def close(a, b, n=32):
    np.testing.assert_allclose(a, b, rtol=n * eps, atol=n * eps)


def concentration(a):
    kg = a["sediment_kg"]
    w = a["gauge_m3"]
    c = a["concentration_mg_l"]
    close(a["class_kg"].sum(axis=1), kg)
    close(a["routed_m3"] + a["regional_gain_m3"], w, 512)
    assert np.array_equal(w == 0, np.isnan(c))
    close(c[w > 0], 1000 * kg[w > 0] / w[w > 0])


def audit(name, folder, n, source, depth=0.6, frac=0.8, initial=6.0):
    l, g, x = [read(folder, k) for k in ("ledger", "gauge", "interval")]
    dates = np.arange("0001-01-01", "0004-01-01", dtype="datetime64[D]")
    assert np.array_equal(g["date"], dates)
    for a, key, count, step, start in (
        (l, "reach_id", n, 1, 1),
        (x, "start_s", 144, 600, 0),
    ):
        assert np.array_equal(a["date"], dates.repeat(count))
        assert np.array_equal(
            a[key], np.tile(np.arange(count) * step + start, len(dates))
        )
    q = lambda key: l[key].reshape(-1, n)
    opening = q("opening_shallow_m3")
    stock = q("closing_shallow_m3")
    cap = q("capacity_m3")
    spill = q("closing_spill_m3")
    h = q("hill_recharge_m3")
    j = q("channel_recharge_m3")
    close(cap, 36 * depth)
    assert np.all((stock >= 0) & (stock <= cap)) and np.all(j >= 0)
    close(opening[1:], stock[:-1])
    close(q("opening_spill_m3")[1:], spill[:-1])
    close(q("opening_spill_m3"), q("spill_admitted_m3"))
    close(q("opening_spill_m3")[0], 0)
    withdrawn = opening * (-math.expm1(-0.1))
    close(q("spring_m3"), withdrawn * frac)
    close(q("deep_seepage_m3"), withdrawn * (1 - frac))
    before = opening - withdrawn + j
    assert np.all(before <= cap + 32 * eps * cap)
    close(stock, np.minimum(cap, before + h))
    close(spill, np.maximum(0, before + h - cap))
    assert np.all(spill <= h)
    # Original contributor slots only. Rebuild local sums from pass projections.
    structure = root / "runs" / ("scale.str" if n == 400 else "fork.str")
    for i, line in enumerate(structure.read_text().splitlines()[1:]):
        hills = [int(v) for v in line.split()[1:4] if int(v)]
        posted = sum(
            pq.read_table(
                source / "interchange" / f"H{v}.recharge.parquet",
                columns=["bottom_drainage_m3"],
            )[0].to_numpy()
            for v in hills
        )
        assert np.array_equal(posted, h[:, i])
    w = pq.read_table(
        folder / "interchange" / "chnwb.parquet", columns=["Area (m^2)", "Dp (mm)"]
    )
    debit = w[0].to_numpy() * w[1].to_numpy() / 1000
    # Dp accumulates 24 REAL depths. The receiver records realized f64 volumes.
    np.testing.assert_allclose(
        debit, l["channel_recharge_m3"], rtol=26 * 2**-23, atol=0
    )
    b = g["opening_aquifer_m3"]
    area = g["basin_area_m2"]
    close(b[0], area[0] * initial / 1000)
    close(b[1:], g["closing_aquifer_m3"][:-1])
    close(g["deep_seepage_m3"], q("deep_seepage_m3").sum(axis=1), n + 1)
    gain = g["regional_gain_m3"]
    scale = 1000 * b / area / 6
    close(gain, b * scale / (1 + scale))
    close(g["closing_aquifer_m3"], b / (1 + scale) + g["deep_seepage_m3"])
    close(g["gauge_peak_m3_s"], g["routed_peak_m3_s"] + gain / 86400)
    concentration(g)
    concentration(x)
    flags = (x["sediment_kg"] > 0) & (x["gauge_m3"] == 0)
    assert np.array_equal(x["mass_without_water"], flags)
    assert np.array_equal(g["mass_without_water"], flags.reshape(-1, 144).any(axis=1))
    for key in ["regional_gain_m3", "routed_m3", "gauge_m3", "sediment_kg", "class_kg"]:
        y = x[key].reshape(len(dates), 144, -1)
        close(y.sum(axis=1), g[key].reshape(len(dates), -1), 512)
    close(
        x["regional_gain_m3"].reshape(-1, 144)[:, :143] * 144,
        np.repeat(gain[:, None], 143, axis=1),
    )
    native = pq.read_table(folder / "interchange" / "sediment.channel.daily.parquet")
    close(
        native["sediment_export_kg"].to_numpy().reshape(-1, n)[:, -1],
        g["sediment_kg"],
        2048,
    )
    if name == "dry":
        assert not x["gauge_m3"].any() and not h.any() and not j.any()
    if name == "pulse":
        assert spill[364].sum() > 0
    if name in ("pulse", "control"):
        with (root / (name + "-spill.csv")).open("w") as f:
            fields = [
                "date",
                "reach_id",
                "hill_recharge_m3",
                "channel_recharge_m3",
                "spring_m3",
                "opening_spill_m3",
                "closing_shallow_m3",
                "closing_spill_m3",
                "channel_intake_m3",
            ]
            out = csv.writer(f, lineterminator="\n")
            out.writerow(fields)
            first = np.flatnonzero(spill.sum(axis=1) > 0)[0]
            for d in sorted(
                set(range(max(0, first - 1), first + 3)) | set(range(363, 367))
            ):
                for k in range(n):
                    out.writerow(l[key][d * n + k] for key in fields)
    metrics = [
        name,
        n,
        len(dates),
        h.sum(),
        j.sum(),
        spill.sum(),
        spill[364].sum(),
        q("spring_m3").sum(),
        q("deep_seepage_m3").sum(),
        q("channel_intake_m3").sum(),
        q("channel_soil_return_m3").sum(),
        g["routed_m3"].sum(),
        gain.sum(),
        g["gauge_m3"].sum(),
        max(g["routed_peak_m3_s"]),
        max(g["gauge_peak_m3_s"]),
        g["sediment_kg"].sum(),
        max(abs(l["shallow_residual_m3"])),
        max(abs(g["aquifer_residual_m3"])),
        max(abs(g["gauge_residual_m3"])),
        max(abs(g["basin_residual_m3"])),
        g["basin_residual_m3"].sum(),
    ]
    print(*metrics, flush=True)
    return metrics


def sources():
    control = root / "control"
    alt = root / "dilution"
    for path in [
        "storage.csv",
        "budget.csv",
        "steps.csv",
        "interchange/reach_groundwater.parquet",
        "interchange/soil_pw0.parquet",
        "interchange/sediment.channel.daily.parquet",
    ]:
        assert (control / path).read_bytes() == (alt / path).read_bytes(), path
    g = read(control, "gauge")
    altg = read(alt, "gauge")
    valid = g["sediment_kg"] > 0
    assert np.any(g["concentration_mg_l"][valid] < altg["concentration_mg_l"][valid])
    for k in ["routed_m3", "routed_peak_m3_s", "sediment_kg", "class_kg"]:
        assert np.array_equal(g[k], altg[k])
    a = np.genfromtxt(control / "storage.csv", names=True, delimiter=",")
    a = a[a["element"] == 0]
    # R3's initial substrate uses the native CHNEDM and bottom footprint.
    # All three D2 sections are identical. Compare aggregate fresh loss
    # against one reach's reserve, a stricter bound than all three combined.
    length, width = 30.0, float(np.float32(1.2))
    depth = float(np.float32(np.float32(900.0) * np.float32(3.281)))
    reserve = depth * width * 3.281 * length * 3.281 * 96 * 0.45359237
    assert np.all(a["fresh_kg"] >= 0) and a["fresh_kg"].sum() < reserve
    print("minimum remaining substrate per reach (kg)", reserve - a["fresh_kg"].sum())
    totals = []
    assert len(a) == 1095 * 5
    for origin in ("hill", "channel"):
        field = lambda key, origin=origin: a[f"{key}_{origin}_kg"]
        incoming = field("in") + (a["fresh_kg"] if origin == "channel" else 0)
        outgoing = field("out")
        residual = (
            field("opening")
            + field("opening_suspended")
            + incoming
            - outgoing
            - field("closing")
            - field("closing_suspended")
        )
        close(
            residual / (1 + incoming + field("opening") + field("opening_suspended")),
            0,
            4096,
        )
        close(
            field("opening") + field("deposited"),
            field("released") + field("closing"),
            1024,
        )
        close(field("opening")[5:], field("closing")[:-5])
        close(field("opening_suspended")[5:], field("closing_suspended")[:-5])
        totals.append(
            [
                origin,
                incoming.sum(),
                outgoing.sum(),
                field("closing")[-5:].sum(),
                field("closing_suspended")[-5:].sum(),
                max(abs(residual)),
            ]
        )
    close((a["out_hill_kg"] + a["out_channel_kg"]).reshape(-1, 5), g["class_kg"], 1024)
    step = np.genfromtxt(control / "steps.csv", delimiter=",", names=True)
    x = read(control, "interval")
    close(step["mean_m3_s"] * 600, x["routed_m3"])
    for k in range(5):
        close(step[f"class{k + 1}_kg"], x["class_kg"][:, k])
    with (root / "sources.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "source",
                "input_kg",
                "outlet_kg",
                "closing_bed_kg",
                "closing_suspended_kg",
                "max_residual_kg",
            ]
        )
        out.writerows(totals)
    print("source totals", totals)
    peak = np.argmax(g["sediment_kg"])
    print(
        "max mass date",
        g["date"][peak],
        [(z["gauge_m3"][peak], z["concentration_mg_l"][peak]) for z in (g, altg)],
    )


def fingerprint(path):
    h = hashlib.sha256()
    for f in sorted(p for p in path.rglob("*") if p.is_file()):
        h.update(
            f.relative_to(path).as_posix().encode()
            + b"\0"
            + hashlib.sha256(f.read_bytes()).digest()
        )
    return h.hexdigest()


def budget():
    bench = root / "bench"
    rows = list(csv.DictReader((bench / "samples.csv").read_text().splitlines()))
    assert len(rows) == 24
    with (root / "comparison.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "case",
                "terminal_m3",
                "peak_m3_s",
                "sediment_kg",
                "peak_year",
                "peak_julian",
            ]
        )
        for key in [
            "archive-baseline",
            "archive-candidate",
            "paired-baseline",
            "paired-candidate",
        ]:
            rows0 = pq.read_table(
                bench / (key + "-2/output/interchange/ebe_pw0.parquet")
            )
            peak = rows0["peak_runoff"].to_numpy()
            i = int(peak.argmax())
            out.writerow(
                [
                    key,
                    rows0["runoff_volume"].to_numpy().sum(),
                    peak[i],
                    rows0["sediment_yield"].to_numpy().sum(),
                    rows0["year"][i].as_py(),
                    rows0["julian"][i].as_py(),
                ]
            )
    for case in ["archive", "paired"]:
        for model in ["baseline", "candidate"]:
            folders = [bench / f"{case}-{model}-{i}" for i in range(1, 7)]
            keys = {
                (
                    fingerprint(f / "output"),
                    hashlib.sha256((f / "stderr").read_bytes()).hexdigest(),
                )
                for f in folders
            }
            assert len(keys) == 1
            if case == "archive":
                f = frozen / "bench/gw0-baseline-2"
                assert (
                    fingerprint(f / "output"),
                    hashlib.sha256((f / "stderr").read_bytes()).hexdigest(),
                ) in keys
            print(case, model, keys)
        times = {
            (r["model"], int(r["repeat"])): float(r["wall_s"])
            for r in rows
            if r["case"] == case
        }
        ratios = [times["candidate", j] / times["baseline", j] for j in range(2, 7)]
        print(case, ratios, statistics.median(ratios), max(ratios))
        assert statistics.median(ratios) <= 1.05, case


if __name__ == "__main__":
    budget()
    with (root / "balances.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "case",
                "reaches",
                "days",
                "hill_m3",
                "bed_m3",
                "spill_m3",
                "first_dec31_pending_m3",
                "spring_m3",
                "seepage_m3",
                "intake_m3",
                "return_m3",
                "routed_m3",
                "gain_m3",
                "gauge_m3",
                "routed_peak_m3_s",
                "gauge_peak_m3_s",
                "kg",
                "max_reach_error_m3",
                "max_aquifer_error_m3",
                "max_gauge_error_m3",
                "max_basin_error_m3",
                "sum_basin_error_m3",
            ]
        )
        for name in ["control", "dilution", "dry", "pulse", "scale"]:
            if name == "scale":
                row = audit(
                    name, root / "bench/paired-candidate-2/output", 400, root / "output"
                )
            elif name in ("dry", "pulse"):
                row = audit(
                    name, root / name, 3, root / (name + "hills"), 0.001, 0.0, 0.0
                )
            else:
                row = audit(
                    name,
                    root / name,
                    3,
                    root / "forkhill",
                    initial=6.0 if name == "control" else 0.0,
                )
            out.writerow(row)
    sources()
