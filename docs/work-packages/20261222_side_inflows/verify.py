"""Supplement the existing confluence audit with source and window balances."""

import csv
import math
import runpy
import sys
from collections import defaultdict
from pathlib import Path

from run import CASES, HERE, PAIR

# isort: split
# run adds the confluence scripts to sys.path.
from audit import EPS, SLOTS, audit, rows, trace

kamloops = runpy.run_path(str(HERE.parent / "20261222_kamloops/audit.py"))
write = kamloops["write"]
close = kamloops["close"]


def banks(path):
    with path.open() as stream:
        for line in stream:
            if line.startswith("BANK "):
                raw = line.translate(str.maketrans("[],", "   ")).split()[1:]
                record = list(map(float, raw))
                assert len(record) == 61 and all(
                    math.isfinite(v) and v >= 0 for v in record
                )
                yield record


def verify(root, case):
    site = root / case / "1143"
    totals, _, errors = audit(root / case, PAIR)
    total = totals[0]
    path = site / "1"
    total["negative_raw_days"] = sum(
        r["negative_raw_reaches"] > 0 for r in rows(path / "sediment_budget.csv")
    )
    series = defaultdict(list)
    sources = defaultdict(float)
    annual = defaultdict(float)
    deliveries = defaultdict(float)
    tributary = defaultdict(float)
    # Reach 3 can only export hill 1, reach 4 can only export hill 2.
    # Compare the mass reaching the junction with annual outlet labels.
    daily = []
    opening = 0.0
    stocks = {}
    held = [[0.0] * 25 for _ in range(3)]
    arrivals = banks(site / "probe.log")
    bed = rows(path / "bed_storage.csv")
    passes = list(rows(site / "boundary.csv"))
    for n, v in enumerate(trace(site / "probe.log")):
        y, j = map(int, v[:2])
        stamp = f"{y}/{j:03}"
        ledger = {}
        for _ in range(20):
            row = next(bed)
            ledger[int(row["element"]), int(row["class"])] = row
        supplied = added = lost = side_carry = 0.0
        for m in range(3):
            b = next(arrivals)
            side = case != "head" and m < 2
            assert b[:4] == [y, j, m, side]
            added += b[4]
            lost += b[5]
            assert b[11:36] == held[m]
            held[m] = b[36:]
            side_carry += sum(held[m][4::5])
            for k in range(1, 6):
                kg = ledger[m + 3, k]["local_hill_kg"]
                assert b[5 + k] == (kg if side else 0.0)
                if m < 2:
                    sources[m, k] += kg
                    annual[y, m + 1] += kg
                    tributary[y, m + 1] += ledger[m + 3, k]["out_hill_kg"]
            if m < 2:
                p = passes[n + m * total["days"]]
                supplied += p["surface_m3"] + p["lateral_m3"] + p["baseflow_m3"]
        stocks[y] = math.fsum(
            ledger[5, k][field]
            for k in range(1, 6)
            for field in ("closing_hill_kg", "closing_suspended_hill_kg")
        )
        closing = sum(v[28:31])
        series["water_m3"].append(
            (supplied + added, v[18] + lost, opening, closing, sum(v[16:18]))
        )
        opening = closing
        for k in range(1, 6):
            r = ledger[0, k]

            def both(field, r=r):
                return r[field + "_hill_kg"] + r[field + "_channel_kg"]

            close(
                r["local_hill_kg"], sum(ledger[e, k]["local_hill_kg"] for e in (3, 4))
            )
            deliveries[y] += r["out_hill_kg"]
            series[f"class{k}_kg"].append(
                (
                    r["local_hill_kg"] + r["fresh_kg"] + both("released"),
                    both("out") + both("deposited"),
                    both("opening_suspended"),
                    both("closing_suspended"),
                    0.0,
                )
            )
        series["sediment_kg"].append(
            tuple(
                map(
                    sum,
                    zip(
                        *(series[f"class{k}_kg"][-1] for k in range(1, 6)), strict=True
                    ),
                )
            )
        )
        daily.append(
            {
                "date": stamp,
                "outlet_m3": v[18],
                "junction_in_kg": v[19] + v[20],
                "outlet_kg": v[21],
                "suspended_kg": series["sediment_kg"][-1][3],
                "side_suspended_kg": side_carry,
            }
        )
    assert next(bed, None) is None and next(arrivals, None) is None
    assert min(sources.values()) > 0
    assert bool(max(d["side_suspended_kg"] for d in daily)) == (case != "head")
    report = kamloops["parquet"](path, "sediment_delivery.hill")
    assert (
        len(report) == len(annual) == len({(r["year"], r["wepp_id"]) for r in report})
    )
    for r in report:
        close(r["hillslope_export_kg"], annual[r["year"], r["wepp_id"]], 4 * 2**-23)
    retained = [0.0, 0.0]
    years = []
    for y, kg in deliveries.items():
        for m, deck in enumerate(PAIR):
            sent = tributary[y, m + 1]
            (delivered,) = [
                r["outlet_delivery_kg"]
                for r in report
                if (r["year"], r["wepp_id"]) == (y, m + 1)
            ]
            retained[m] += sent - delivered
            assert 0 <= delivered and retained[m] >= 0
            years.append(
                {
                    "case": case,
                    "year": y,
                    "deck": deck,
                    "hill_kg": annual[y, m + 1],
                    "junction_in_hill_kg": sent,
                    "outlet_delivery_kg": delivered,
                    "remaining_at_junction_kg": retained[m],
                }
            )
        close(sum(retained), stocks[y], 4 * total["days"] * SLOTS * EPS)
        close(
            kg,
            math.fsum(r["outlet_delivery_kg"] for r in report if r["year"] == y),
            4 * 366 * SLOTS * EPS,
        )
    by_hill = []
    for m, deck in enumerate(PAIR):
        delivered = math.fsum(
            r["outlet_delivery_kg"] for r in report if r["wepp_id"] == m + 1
        )
        by_hill.append(
            dict(
                case=case,
                deck=deck,
                **{f"class{k}_kg": sources[m, k] for k in range(1, 6)},
                outlet_delivery_kg=delivered,
            )
        )
    kamloops["balances"](site, series)
    bounds = []
    balances = list(rows_balances(site))
    for field in series:
        values = [r for r in balances if r["quantity"] == field]
        assert len(values) == math.ceil(len(daily) / 7) + 1
        assert all(float(r["relative"] or 0) <= 1e-7 for r in values)
        worst = max(values, key=lambda r: float(r["relative"] or 0))
        bounds.append(dict(case=case, windows=len(values) - 1, span="worst", **worst))
        bounds.append(
            dict(case=case, windows=len(values) - 1, span="full", **values[-1])
        )
    return (
        [dict(case=case, **total)],
        by_hill,
        bounds,
        years,
        daily,
        [dict(case=case, **e) for e in errors],
    )


def rows_balances(site):
    with (site / "balances.csv").open() as f:
        yield from csv.DictReader(f)


def compare(head, side):
    for key in list(head[0])[1:]:
        a, b = max(
            zip(head, side, strict=True), key=lambda p: abs(p[0][key] - p[1][key])
        )
        assert a["date"] == b["date"]
        yield {
            "quantity": key,
            "date": a["date"],
            "head": a[key],
            "side": b[key],
            "difference": b[key] - a[key],
            "sum_abs_daily": math.fsum(
                abs(s[key] - h[key]) for h, s in zip(head, side, strict=True)
            ),
        }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    totals, hills, bounds, years, daily, errors = zip(
        *(verify(root, case) for case in CASES), strict=True
    )
    assert daily[1] == daily[2]
    for i in range(2):
        for k in range(1, 6):
            assert len({a[i][f"class{k}_kg"] for a in hills}) == 1
    write(root / "differences.csv", list(compare(daily[0], daily[1])))
    for name, tables in zip(
        ("totals", "hills", "windows", "years", "errors"),
        (totals, hills, bounds, years, errors),
        strict=True,
    ):
        write(root / (name + ".csv"), [r for table in tables for r in table])
