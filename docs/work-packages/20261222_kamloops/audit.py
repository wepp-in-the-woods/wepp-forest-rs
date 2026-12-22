"""Manual reconstruction using the original outlet products and full-reach observations."""

import csv
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

DAYS = range(1, 367)
REACHES = range(54, 75)
CLASSES = range(1, 6)
EPS = sys.float_info.epsilon
REAL = 2**-23
SLOTS = 144


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def rows(file):
    with file.open() as stream:
        for r in csv.DictReader(stream):
            yield {k: float(v) for k, v in r.items()}


def parquet(folder, name):
    return pq.read_table(folder / "interchange" / (name + ".parquet")).to_pylist()


def write(path, table):
    with path.open("w") as f:
        w = csv.DictWriter(f, table[0], lineterminator="\n")
        w.writeheader()
        w.writerows(table)


def close(x, y, limit=4 * SLOTS * EPS):
    assert abs(x - y) <= limit * max(abs(x), abs(y)) + SLOTS * math.ulp(0.0), (
        x,
        y,
        limit,
    )


def compare_files(root):
    a, b = (root / str(n) / "output" for n in (1, 8))

    def files(folder):
        return {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}

    original = files(a)
    assert original == files(b)
    for p in original:
        assert (a / p).read_bytes() == (b / p).read_bytes(), p
    assert (a.parent / "boundary.csv").read_bytes() == (
        b.parent / "boundary.csv"
    ).read_bytes()
    extra = root / "observed"
    for p in files(extra):
        if p.name == "bed_storage.csv":
            assert list(rows(b / p)) == [
                r for r in rows(extra / p) if r["element"] in (0, 74)
            ]
        elif p.name in ("chanwb.parquet", "chan.out.parquet", "ebe_pw0.parquet"):
            key = "element_id" if p.name == "ebe_pw0.parquet" else "Elmt_ID"
            assert parquet(b, p.stem) == [
                r for r in parquet(extra, p.stem) if r[key] == 74
            ]
        else:
            assert (extra / p).read_bytes() == (b / p).read_bytes(), p
    print(len(original), "products matched", flush=True)


def reports(folder):
    passes = parquet(folder, "H.pass")
    by_hill = {(r["julian"], r["wepp_id"]): r for r in passes}
    assert len(passes) == len(by_hill) == 53 * 366
    boundary = list(rows(folder.parent / "boundary.csv"))
    assert len(boundary) == len(passes)
    for p in boundary:
        r = by_hill[p["day"], p["hill"]]
        assert p["year"] == r["year"] == 2060
        for key, field in (
            ("runvol", "surface_m3"),
            ("sbrunv", "lateral_m3"),
            ("gwbfv", "baseflow_m3"),
        ):
            assert abs(r[key] - p[field]) <= 0.5e-9 + math.ulp(r[key]), (
                r[key],
                p[field],
            )
    hydro = parquet(folder, "totalwatsed3")
    budget = list(rows(folder / "sediment_budget.csv"))
    events = parquet(folder, "ebe_pw0")
    water = parquet(folder, "chanwb")
    peaks = parquet(folder, "chan.out")
    daily = []
    for j, t, b, e, w, p in zip(DAYS, hydro, budget, events, water, peaks, strict=True):
        assert all(x["year"] == 2060 and x["julian"] == j for x in (t, e, w, p))
        assert (e["element_id"], b["year"], b["day"]) == (74, 2060, j)
        h = [by_hill[j, i] for i in range(1, 54)]

        def total(key, hills=h):
            return sum(r[key] for r in hills)

        for key in ("runvol", "sbrunv", "tdet", "tdep"):
            close(total(key), t[key])
        for k in CLASSES:
            close(sum(r["runvol"] * r[f"sedcon_{k}"] for r in h), t[f"seddep_{k}"])
        close(t["sed_del"], b["hills_kg"], 4 * REAL)
        assert e["sediment_yield"] == b["outlet_kg"]
        assert e["runoff_volume"] == w["Outflow (m^3)"]
        assert e["peak_runoff"] == p["Peak_Discharge (m^3/s)"]
        daily.append(
            {
                "julian": j,
                "surface_m3": t["runvol"],
                "lateral_m3": t["sbrunv"],
                "base_m3": total("gwbfv"),
                "hill_det_kg": t["tdet"],
                "hill_dep_kg": t["tdep"],
                "hill_export_kg": b["hills_kg"],
                "fresh_kg": b["detached_kg"],
                "out_m3": e["runoff_volume"],
                "peak_m3_s": e["peak_runoff"],
                "out_kg": e["sediment_yield"],
            }
        )
    loss = {r["key"]: r["value"] for r in parquet(folder, "loss_pw0.out")}
    close(
        sum(r["out_m3"] for r in daily), loss["Avg. Ann. water discharge from outlet"]
    )
    close(
        sum(r["out_kg"] for r in daily),
        1000 * loss["Avg. Ann. sediment discharge from outlet"],
    )
    delivery = parquet(folder, "sediment_delivery.hill")
    assert len(delivery) == 53
    origin = sum(
        r["out_hill_kg"] for r in rows(folder / "bed_storage.csv") if r["element"] == 0
    )
    close(sum(r["outlet_delivery_kg"] for r in delivery), origin)
    active = {int(p["hill"]) for p in boundary if p["sediment_kg"] > 0}
    assert {r["wepp_id"] for r in delivery if r["outlet_delivery_kg"] > 0} == active
    stocks = [r for r in rows(folder / "bed_storage.csv") if r["element"] == 0]
    sources = []
    for kind, field in (("hill", "hill_export_kg"), ("channel", "fresh_kg")):
        supplied = math.fsum(r[field] for r in daily)
        exported = math.fsum(r[f"out_{kind}_kg"] for r in stocks)
        bed = sum(r[f"closing_{kind}_kg"] for r in stocks[-5:])
        held = sum(r[f"closing_suspended_{kind}_kg"] for r in stocks[-5:])
        close(supplied, exported + bed + held, 4 * SLOTS * len(DAYS) * EPS)
        sources.append(
            {
                "model": "standard"
                if folder.parent.name == "standard"
                else "distributed",
                "origin": kind,
                "supply_kg": supplied,
                "out_kg": exported,
                "bed_kg": bed,
                "suspended_kg": held,
            }
        )
    assert active == {45}
    return daily, boundary, sources


def compare(root, standard, distributed):
    table = []
    focus = set()
    for field in list(distributed[0])[1:]:
        a, b = ([r[field] for r in daily] for daily in (standard, distributed))
        agg = max if field == "peak_m3_s" else math.fsum
        i = max(range(366), key=lambda i, a=a, b=b: abs(a[i] - b[i]))
        focus.update([i, b.index(max(b))])
        table.append(
            {
                "quantity": field,
                "stat": "maximum" if agg == max else "sum",
                "standard": agg(a),
                "distributed": agg(b),
                "change": agg(b) - agg(a),
                "max_abs_day": i + 1,
                "standard_day": a[i],
                "distributed_day": b[i],
                "day_change": b[i] - a[i],
            }
        )
    write(root / "comparison.csv", table)
    focus.update(i for i, r in enumerate(distributed) if r["surface_m3"])
    write(
        root / "events.csv",
        [
            {"model": label, **values[i]}
            for i in sorted(focus)
            for label, values in (("standard", standard), ("distributed", distributed))
        ],
    )


def trace(root):
    names = [
        "year",
        "day",
        "element",
        "area",
        "base",
        "held",
        "source",
        "inherited",
        "added",
        "removed",
        "opening",
        "out",
        "closing",
        "error",
        "cut",
        "start",
        "end",
        "peak",
    ]
    with (root / "observed.log").open() as f:
        for line in f:
            if line.startswith("NET "):
                yield dict(zip(names, map(float, line.split()[1:]), strict=True))


def network(root, boundary):
    path = root / "observed"
    runs = root / "runs"
    topology = [
        list(map(int, line.split()))
        for line in (runs / "pw0.str").read_text().splitlines()[1:]
    ]
    positions = {
        hill: (e, i)
        for e, a in zip(REACHES, topology, strict=True)
        for i, hill in enumerate(a[1:4])
        if hill
    }
    incoming = defaultdict(float)
    side = defaultdict(float)
    for p in boundary:
        e, slot = positions[p["hill"]]
        assert e == p["element"]
        v = p["surface_m3"] + p["lateral_m3"] + p["baseflow_m3"]
        incoming[p["day"], e] += v
        if slot < 2:
            side[p["day"]] += v
    water = iter(parquet(path, "chanwb"))
    events = iter(parquet(path, "ebe_pw0"))
    channel = {
        (r["julian"], r["wepp_id"]): r for r in parquet(path, "sediment.channel.daily")
    }
    sed = iter(channel.values())
    bed = rows(path / "bed_storage.csv")
    observed = trace(root)
    prior = {}
    cut = defaultdict(float)
    depletion = defaultdict(float)
    steps = rows(path / "sediment_steps.csv")
    series = defaultdict(list)
    summary = []
    for j in DAYS:
        net = {}
        for e in REACHES:
            q = next(observed)
            w, t, s = next(water), next(events), next(sed)
            assert (q["year"], q["day"], q["element"]) == (2060, j, e)
            assert all(row["julian"] == j and row["year"] == 2060 for row in (s, t, w))
            assert s["wepp_id"] == t["element_id"] == w["Elmt_ID"] == e
            assert w["Outflow (m^3)"] == t["runoff_volume"] == f32(q["out"])
            assert (
                w["Storage (m^3)"] == f32(q["closing"])
                and w["Baseflow (m^3)"] == q["base"]
            )
            assert q["peak"] == t["peak_runoff"]
            assert q["cut"] >= cut[e] and q["held"] == 0
            cut[e] = q["cut"]
            parents = [net[i] for i in topology[e - 54][4:7] if i]
            upstream = sum(v["out"] for v in parents)
            close(q["inherited"], upstream, REAL)
            close(q["source"], upstream + incoming[j, e], 4 * REAL)
            net[e] = q
        inputs = sum(incoming[j, e] for e in REACHES)

        def total(field, reaches=net):
            return sum(q[field] for q in reaches.values())

        series["water_m3"].append(
            (
                inputs + total("added"),
                total("removed") + q["out"],
                total("opening"),
                total("closing"),
                total("inherited"),
            )
        )
        ledger = {}
        for _ in range(22 * 5):
            r = next(bed)
            e, k = int(r["element"]), int(r["class"])
            assert (
                (r["year"], r["day"]) == (2060, j)
                and min(r.values()) >= 0
                and math.isfinite(sum(r.values()))
            )
            ledger[e, k] = r
            for origin in ("hill", "channel"):

                def get(field, r=r, origin=origin):
                    return r[f"{field}_{origin}_kg"]

                start, end = get("opening"), get("closing")
                suspended, held = get("opening_suspended"), get("closing_suspended")
                assert prior.get((e, k, origin), (0.0, 0.0)) == (start, suspended)
                prior[e, k, origin] = end, held
                fresh = r["fresh_kg"] if origin == "channel" else 0.0
                close(start + get("deposited"), end + get("released"))
                close(start + suspended + get("in") + fresh, end + held + get("out"))

        def both(e, k, field, data=ledger):
            return sum(
                data[e, k][f"{field}_{origin}_kg"] for origin in ("hill", "channel")
            )

        for k in CLASSES:
            r = ledger[0, k]
            close(
                r["local_hill_kg"], sum(ledger[e, k]["local_hill_kg"] for e in REACHES)
            )
            close(r["fresh_kg"], sum(ledger[e, k]["fresh_kg"] for e in REACHES))
            for origin in ("hill", "channel"):
                assert r[f"out_{origin}_kg"] == ledger[74, k][f"out_{origin}_kg"]
            series[f"class{k}_kg"].append(
                (
                    r["local_hill_kg"] + r["fresh_kg"] + both(0, k, "released"),
                    both(0, k, "out") + both(0, k, "deposited"),
                    both(0, k, "opening_suspended"),
                    both(0, k, "closing_suspended"),
                    0.0,
                )
            )
        series["sediment_kg"].append(
            tuple(
                map(
                    sum,
                    zip(*(series[f"class{k}_kg"][-1] for k in CLASSES), strict=True),
                )
            )
        )
        for e in REACHES:
            depletion[e] += sum(ledger[e, k]["fresh_kg"] for k in CLASSES)
            for field, col in (
                ("out", "sediment_export_kg"),
                ("closing", "bed_storage_end_kg"),
                ("deposited", "bed_deposition_kg"),
                ("released", "bed_remobilization_kg"),
            ):
                close(sum(both(e, k, field) for k in CLASSES), channel[j, e][col])
        outlet_volume = 0.0
        mass = [0.0] * 5
        prev = q["opening"]
        for i in range(1, SLOTS + 1):
            row = next(steps)
            assert (row["year"], row["day"], row["element"], row["end_s"]) == (
                2060,
                j,
                74,
                600 * i,
            )
            assert row["opening_m3"] == prev
            outlet_volume += 600 * row["mean_m3_s"]
            prev = row["closing_m3"]
            for k in CLASSES:
                mass[k - 1] += row[f"class{k}_kg"]
        assert prev == q["closing"] and outlet_volume == q["out"]
        for k in CLASSES:
            close(mass[k - 1], both(0, k, "out"))
        summary.append(
            {
                "julian": j,
                "side_m3": side[j],
                "head_m3": inputs - side[j],
                "exchange_m3": total("added") - total("removed"),
                "out_m3": q["out"],
                "storage_m3": total("closing"),
                "bed_kg": sum(both(0, k, "closing") for k in CLASSES),
                "suspended_kg": series["sediment_kg"][-1][3],
                "max_step_error_m3": max(x["error"] for x in net.values()),
            }
        )
    for it in (water, events, sed, bed, observed, steps):
        assert next(it, None) is None
    for e in REACHES:
        close(cut[e], depletion[e], 4 * SLOTS * len(DAYS) * EPS)
    # Original 99.1 profiles, with a 96 lb/ft³ dry substrate (channel_r3.rs).
    slope = (runs / "pw0.slp").read_text().splitlines()
    params = (runs / "pw0.chn").read_text().splitlines()
    reserve = []
    for i, e in enumerate(REACHES):
        width, length = (f32(float(x.split()[1])) for x in slope[2 + 3 * i : 4 + 3 * i])
        depth = f32(float(params[12 + 10 * i].split()[3]))
        stock = (
            f32(depth * f32(3.281)) * (width * 3.281) * length * 3.281 * 96 * 0.45359237
        )
        assert stock >= cut[e]
        reserve.append(
            {
                "element": e,
                "area_m2": net[e]["area"],
                "initial_kg": stock,
                "substrate_cut_kg": cut[e],
                "remaining_kg": stock - cut[e],
            }
        )
    write(root / "substrate.csv", reserve)
    write(root / "routing.csv", summary)
    return series


def balances(root, series):
    table = []
    for name, values in series.items():
        for i in [*range(0, len(values), 7), None]:
            part = values[i : i + 7] if i is not None else values
            given, used, _, _, internal = map(math.fsum, zip(*part, strict=True))
            opening, closing = part[0][2], part[-1][3]
            residual = given - used - (closing - opening)
            scale = max(given, used, abs(closing - opening))
            bound = (
                4 * REAL * (given + internal)
                if name == "water_m3"
                else 4 * SLOTS * EPS * (given + used + opening + closing)
            )
            ratio = abs(residual) / scale if scale else None
            assert abs(residual) <= bound, (name, i, residual, bound)
            table.append(
                {
                    "quantity": name,
                    "first": (i or 0) + 1,
                    "last": (i or 0) + len(part),
                    "inputs": given,
                    "outputs": used,
                    "opening": opening,
                    "closing": closing,
                    "residual": residual,
                    "scale": scale,
                    "relative": ratio,
                    "bound": bound,
                }
            )
    write(root / "balances.csv", table)
    print("maximum relative", max(r["relative"] or 0 for r in table))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    compare_files(root)
    distributed, boundary, sources = reports(root / "8/output")
    standard, _, baseline = reports(root / "standard/output")
    write(root / "sources.csv", baseline + sources)
    compare(root, standard, distributed)
    balances(root, network(root, boundary))
