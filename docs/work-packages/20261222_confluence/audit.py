"""Compare clean products and reconstruct network balances from daily ledgers."""

import csv
import math
import struct
import sys
from calendar import isleap
from pathlib import Path

from replay import PAIRS, products

EPS = sys.float_info.epsilon
SLOTS = 144
REAL = struct.Struct("f")


def real(v):
    return REAL.unpack(REAL.pack(v))[0]


def rows(path):
    with path.open() as f:
        for row in csv.DictReader(f):
            yield {k: float(x) for k, x in row.items()}


def trace(path):
    with path.open() as f:
        for line in f:
            if line.startswith("JOIN "):
                a = list(
                    map(float, line.translate(str.maketrans("[],", "   ")).split()[1:])
                )
                assert len(a) == 40 and all(map(math.isfinite, a))
                yield a


def audit(root, pair):
    site = root / str(pair[0])
    clean = site / "1"
    expected = products(clean)
    assert expected and products(site / "8") == expected == products(site / "probe")
    first, years = (2000, 16) if pair[0] == 485 else (2020, 6)
    dates = [
        (y, j) for y in range(first, first + years) for j in range(1, 366 + isleap(y))
    ]
    passes = list(rows(site / "boundary.csv"))
    assert len(passes) == 2 * len(dates)
    bed = rows(clean / "bed_storage.csv")
    prior = {}
    daily = []
    maxima = {}
    previous = 0.0
    last_suspended = 0.0
    previous_cut = [0.0] * 3
    # Grand Lake uses the fixed R3 footprint and 96 lb/ft³ dry bulk density.
    slope = (site / "w.slp").read_text().splitlines()
    width, length = (real(float(line.split()[1])) for line in slope[2:4])
    depth = real(float((site / "w.chn").read_text().splitlines()[12].split()[3]))
    reserve = (
        real(depth * real(3.281)) * (width * 3.281) * length * 3.281 * 96 * 0.45359237
    )
    key = f"{pair[0]}+{pair[1]}"

    def check(name, x, y, bound=4 * SLOTS * EPS, scale=None):
        err = abs(x - y)
        assert err <= bound * (max(abs(x), abs(y)) if scale is None else scale), (
            key,
            stamp,
            name,
            x,
            y,
        )
        if name not in maxima or err > maxima[name]["error"]:
            maxima[name] = {
                "pair": key,
                "date": stamp,
                "quantity": name,
                "left": x,
                "right": y,
                "error": err,
            }

    days = zip(
        dates,
        trace(site / "probe.log"),
        rows(clean / "sediment_budget.csv"),
        strict=True,
    )
    for n, ((y, j), v, b) in enumerate(days):
        stamp = f"{y:04}/{j:03}"
        assert v[:2] == [y, j] == [b["year"], b["day"]]
        area = v[2:5]
        base, admit, source, exchange, sent, loads = (
            v[5:7],
            v[7:10],
            v[10:13],
            v[13:16],
            v[16:19],
            v[19:22],
        )
        start, end, stock, cut = v[22:25], v[25:28], v[28:31], v[31:34]
        overlap, step, rounding, slot, exact, rounded = v[34:]
        assert all(x >= z for x, z in zip(cut, previous_cut, strict=True))
        previous_cut = cut
        assert (area[0] >= 10000) == (pair[0] == 1143)
        volume = mass = 0.0
        for m in (0, 1):
            p = passes[n + m * len(dates)]
            assert (p["year"], p["day"], p["element"], p["hill"]) == (
                y,
                j,
                m + 3,
                m + 1,
            )
            assert base[m] == real(p["baseflow_m3"])
            volume += p["surface_m3"] + p["lateral_m3"] + p["baseflow_m3"]
            mass += p["sediment_kg"]
        check("base_m3", sum(base), sum(admit), 2**-23)
        check("boundary_kg", mass, b["hills_kg"], 4 * 2**-23)
        # Count only external water. Subtract both internally routed hydrographs.
        external = sum(source) - sum(sent[:2])
        check("external_m3", volume, external, 4 * 2**-23, volume + sum(sent[:2]))
        check(
            "network_m3",
            previous + volume + sum(exchange),
            sent[2] + sum(stock),
            4 * 2**-23,
            previous + volume + sum(sent[:2]) + sum(map(abs, exchange)),
        )
        previous = sum(stock)
        check("outlet_kg", loads[2], b["outlet_kg"])
        data = {}
        for _ in range(20):
            row = next(bed)
            assert (
                (row["year"], row["day"]) == (y, j)
                and min(row.values()) >= 0
                and math.isfinite(sum(row.values()))
            )
            e, k = int(row["element"]), int(row["class"])
            data[e, k] = row
            for origin in ("hill", "channel"):

                def get(field, r=row, o=origin):
                    return r[f"{field}_{o}_kg"]

                before, after = get("opening"), get("closing")
                suspended, held = get("opening_suspended"), get("closing_suspended")
                assert prior.get((e, k, origin), (0.0, 0.0)) == (before, suspended)
                prior[e, k, origin] = after, held
                fresh = row["fresh_kg"] if origin == "channel" else 0.0
                check("bed_kg", before + get("deposited"), after + get("released"))
                check(
                    "origin_kg",
                    before + suspended + get("in") + fresh,
                    after + held + get("out"),
                )

        def total(e, *fields, ledger=data):
            return sum(ledger[e, k][f + "_kg"] for k in range(1, 6) for f in fields)

        for k in range(1, 6):
            assert data[5, k]["local_hill_kg"] == 0.0
            for origin in ("hill", "channel"):
                out = "out_" + origin + "_kg"
                check(
                    "join_" + origin + "_kg",
                    data[3, k][out] + data[4, k][out],
                    data[5, k]["in_" + origin + "_kg"],
                )
                assert data[5, k][out] == data[0, k][out]
        for m in range(3):
            check("sent_kg", loads[m], total(m + 3, "out_hill", "out_channel"))
        check("hill_kg", total(0, "local_hill"), b["hills_kg"])
        check("fresh_kg", total(0, "fresh"), b["detached_kg"])
        suspended = total(0, "closing_suspended_hill", "closing_suspended_channel")
        check("suspended_kg", suspended, b["closing_suspended_kg"])
        opening = total(0, "opening_suspended_hill", "opening_suspended_channel")
        assert opening == last_suspended
        check("opening_kg", opening, b["opening_suspended_kg"])
        last_suspended = suspended
        daily.append(
            {
                "pair": key,
                "date": stamp,
                "pass_m3": volume,
                "head1_base_m3": admit[0],
                "head2_base_m3": admit[1],
                "junction_base_m3": admit[2],
                "exchange_m3": sum(exchange),
                "head1_m3": sent[0],
                "head2_m3": sent[1],
                "junction_in_m3": source[2],
                "out_m3": sent[2],
                "stock_m3": previous,
                "hill_kg": b["hills_kg"],
                "fresh_kg": b["detached_kg"],
                "head1_kg": loads[0],
                "head2_kg": loads[1],
                "out_kg": loads[2],
                "bed_kg": total(0, "closing_hill", "closing_channel"),
                "opening_suspended_kg": opening,
                "suspended_kg": suspended,
                "both_sediment_slots": int(overlap),
                "opening1_m3_s": start[0],
                "opening2_m3_s": start[1],
                "closing1_m3_s": end[0],
                "closing2_m3_s": end[1],
                "step_error_m3": step,
                "join_error_m3": rounding,
                "slot": int(slot),
                "separate_m3": exact,
                "combined_m3": rounded,
            }
        )
    assert next(bed, None) is None
    summed = (
        "pass_m3",
        "head1_base_m3",
        "head2_base_m3",
        "junction_base_m3",
        "exchange_m3",
        "head1_m3",
        "head2_m3",
        "junction_in_m3",
        "out_m3",
        "hill_kg",
        "fresh_kg",
        "head1_kg",
        "head2_kg",
        "out_kg",
        "both_sediment_slots",
    )
    t = {k: math.fsum(d[k] for d in daily) for k in summed}
    for k in ("stock_m3", "bed_kg", "suspended_kg"):
        t[k] = daily[-1][k]
    check("cut_kg", sum(cut), t["fresh_kg"], 4 * SLOTS * len(dates) * EPS)
    t["water_error_m3"] = t["pass_m3"] + t["exchange_m3"] - t["out_m3"] - t["stock_m3"]
    t["mass_error_kg"] = (
        t["hill_kg"] + t["fresh_kg"] - t["out_kg"] - t["bed_kg"] - t["suspended_kg"]
    )
    both = sum(min(d["opening1_m3_s"], d["opening2_m3_s"]) > 0 for d in daily)
    assert max(cut) <= reserve
    totals = {
        "pair": key,
        "days": len(dates),
        "products": len(expected),
        "both_midnights": both,
        "area1_m2": area[0],
        "area2_m2": area[1],
        "area3_m2": area[2],
        "max_cut_kg": max(cut),
        "min_reserve_kg": reserve - max(cut),
        **t,
    }
    focus = {0, 1}
    if pair[0] == 1143:
        focus.add(dates.index((2024, 358)))
    for field in (
        "join_error_m3",
        "step_error_m3",
        "hill_kg",
        "out_m3",
        "suspended_kg",
    ):
        i = max(range(len(daily)), key=lambda i, field=field: daily[i][field])
        focus.update((i, i + 1))
    return (
        [totals],
        [daily[i] for i in sorted(focus) if i < len(daily)],
        list(maxima.values()),
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    results = [audit(root, pair) for pair in PAIRS]
    for name, tables in zip(
        ("totals", "events", "largest"), zip(*results, strict=True), strict=True
    ):
        with (root / (name + ".csv")).open("w") as stream:
            writer = csv.DictWriter(stream, tables[0][0], lineterminator="\n")
            writer.writeheader()
            for table in tables:
                writer.writerows(table)
