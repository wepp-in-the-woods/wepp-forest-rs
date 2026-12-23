"""Manual audit of a single head inflow, an MC4 reach and its R3 stocks."""

import csv
import math
import struct
import sys
from calendar import isleap
from concurrent.futures import ProcessPoolExecutor
from functools import reduce
from operator import add
from pathlib import Path

from replay import CASES, CASES_TO_RUN, HERE

REAL = struct.Struct("f")
EPS = sys.float_info.epsilon
SLOTS = 144
ZERO = (0.0,) * 6
STRIP = str.maketrans("[],", "   ")


def real(x):
    return REAL.unpack(REAL.pack(x))[0]


def stored(x):
    whole, part = divmod(x / 1e-9, 1.0)
    return (whole + (part >= 0.5)) * 1e-9


def dates(idx):
    start, years = (
        (1, 1)
        if idx == "late"
        else (int(CASES[idx][k]) for k in ("first_year", "years"))
    )
    for year in range(start, start + years):
        for day in range(1, 366 + isleap(year)):
            yield year, day


def insert(rows, fields):
    slot = int(fields[0])
    assert 1 <= slot <= SLOTS and slot not in rows
    rows[slot] = tuple(map(float, fields[1:]))


def hills(stream):
    raw = {}
    stamp = None
    for line in stream:
        fields = line.translate(STRIP).split()
        if fields[0] == "RAW":
            insert(raw, fields[3:])
            assert len(raw) == 1 or stamp == fields[1:3]
            stamp = fields[1:3]
        elif fields[0] == "HILL":
            assert not raw or stamp == fields[1:3]
            yield tuple(map(int, fields[1:3])), tuple(map(float, fields[3:])), raw
            raw = {}
    assert not raw


def channel(stream):
    current = None
    for line in stream:
        kind, *fields = line.translate(STRIP).split()
        if kind == "DAY":
            if current:
                yield current
            rows = {"PASS": {}, "IN": {}, "R3": {}}
            current = tuple(map(int, fields[:2])), tuple(map(float, fields[2:])), rows
        elif kind in rows:
            insert(rows[kind], fields)
    yield current


def day_rows(folder, table):
    with (folder / (table + ".csv")).open() as stream:
        for row in csv.DictReader(stream):
            yield {k: float(v) for k, v in row.items()}


def focus(idx):
    with (HERE.parent / "20261222_time_refinement/events.csv").open() as stream:
        selected = {r["date"] for r in csv.DictReader(stream) if r["id"] == str(idx)}
    return selected | {
        "late": {"0001/059", "0001/060", "0001/061"},
        1143: {"2024/358"},
        485: {"2014/013"},
        925: {"2020/355"},
        1617: {"2001/347", "2001/349"},
        1660: {"2001/347", "2001/349"},
    }.get(idx, set())


def reserve_kg():
    # Fixed Grand Lake section, Bed::new and channel_r3.rs. R3 uses
    # 96 lb/ft³ over the original bottom footprint throughout the run.
    fixture = Path("examples/run-files")
    slope = (fixture / "pw0.slp").read_text().splitlines()
    width, length = (real(float(line.split()[1])) for line in slope[2:4])
    depth = float((fixture / "pw0.chn").read_text().splitlines()[12].split()[3])
    depth_ft = real(real(depth) * real(3.281))
    return depth_ft * (width * 3.281) * length * 3.281 * 96 * 0.45359237


def audit(root, idx):
    site = root / str(idx)
    out = root / "control" / str(idx) / "output"
    bed = day_rows(out, "bed_storage")
    boundary = day_rows(root / "control" / str(idx), "boundary")
    threshold = (
        None
        if idx == "late"
        else float((site / "runs/gwcoeff.txt").read_text().splitlines()[3].split()[0])
    )
    prior = {}
    water = 0.0
    daily, events, samples = [], [], []
    maxima = {}
    selected = focus(idx)

    def compare(key, a, b, steps=4 * SLOTS, precision=EPS, scale=None):
        err = abs(a - b)
        assert err <= steps * precision * (
            max(abs(a), abs(b)) if scale is None else scale
        ), (
            idx,
            stamp,
            slot,
            key,
            a,
            b,
        )
        if key not in maxima or err > maxima[key]["absolute"]:
            maxima[key] = {
                "deck": idx,
                "quantity": key,
                "date": stamp,
                "slot": slot,
                "left": a,
                "right": b,
                "absolute": err,
            }

    with (
        (site / "hill.log").open() as h,
        (site / "reach.log").open() as c,
        (out / "sediment_steps.csv").open() as steps,
    ):
        next(steps)
        for date, (hd, vol, raw), (cd, inputs, rows), b, p in zip(
            dates(idx),
            hills(h),
            channel(c),
            day_rows(out, "sediment_budget"),
            boundary,
            strict=True,
        ):
            year, day = date
            stamp = f"{year:04}/{day:03}"
            slot = 0
            assert date == hd == cd == (b["year"], b["day"]) == (p["year"], p["day"]), (
                idx,
                date,
                hd,
                cd,
            )
            assert (p["element"], p["hill"]) == (2, 1)
            surface, lateral, tile, base = map(stored, vol)
            assert (surface, lateral + tile, base) == (
                p["surface_m3"],
                p["lateral_m3"],
                p["baseflow_m3"],
            ), (idx, date, vol, p)
            area, q, lat, bf = inputs
            allowed = threshold is not None and real(area / 10000) >= threshold
            assert (q, lat, bf) == (
                real(surface),
                real(real(lateral) + real(tile)),
                real(base) if allowed else 0.0,
            ), (idx, date, inputs, vol)
            slow = real(real(lat + bf) / 86400)
            passed = rows["PASS"]
            total = reduce(add, (row[0] for row in passed.values()), 0.0)
            original = sum(row[0] for row in raw.values())
            assert passed.keys() == raw.keys() and bool(total) == bool(q), (idx, date)
            compare(
                "pass_day_m3", total, surface if real(surface) != vol[0] else vol[0]
            )
            # The daily transfer multiplies a REAL per-width volume by REAL width.
            compare("surface_day_m3", original, vol[0], 4, 2**-23)
            incoming = [0.0] * 5
            outgoing = [0.0] * 5
            start = water
            inlet = exchange = outed = 0.0
            for slot in range(1, SLOTS + 1):
                x = raw.get(slot, ZERO)
                y = passed.get(slot, ZERO)
                mass = rows["R3"].get(slot, ZERO[1:])
                assert (
                    x[1:] == y[1:] == mass and min(x) >= 0 and (x[0] > 0) == (y[0] > 0)
                ), (idx, date, slot, x, y, mass)
                if total:
                    # Shares partition the whole day. Each six-slot block is
                    # rescaled independently from the hourly discharge.
                    compare("share", x[0] / original, y[0] / total, scale=1.0)
                    if (slot - 1) % 6 == 0:
                        hour = range(slot, slot + 6)
                        before_hour = sum(raw.get(j, ZERO)[0] for j in hour)
                        after_hour = sum(passed.get(j, ZERO)[0] for j in hour)
                    if x[0]:
                        compare(
                            "hour_share", x[0] / before_hour, y[0] / after_hour, 4 * 6
                        )
                direct = real(q * y[0] / total / 600) if total else 0.0
                admitted, local = rows["IN"].get(slot, (0.0, 0.0))
                assert admitted == 600 * real(direct + slow), (
                    idx,
                    date,
                    slot,
                    admitted,
                    direct,
                    slow,
                )
                r = list(map(float, next(steps).split(",")))
                assert (
                    r[:4] == [year, day, 2, 600 * slot]
                    and min(r) >= 0
                    and math.isfinite(sum(r))
                ), (idx, date, slot, r)
                previous = water
                supply, opening, water = r[10:]
                assert opening == previous and supply == admitted + local, (
                    idx,
                    date,
                    slot,
                    r,
                    admitted,
                    local,
                )
                released = 600 * r[4]
                compare("step_m3", opening + supply, water + released, 4)
                assert released or not any(r[5:10])
                if idx == "late" and day == 59:
                    if slot <= 141:
                        assert not (admitted or released or any(mass))
                    elif slot == 142:
                        assert admitted > 0 and any(mass) and not released
                    elif slot == 143:
                        assert released > 0 and any(r[5:10])
                inlet += admitted
                exchange += local
                outed += released
                for k in range(5):
                    incoming[k] += mass[k]
                    outgoing[k] += r[5 + k]
                if (
                    idx == "late"
                    and (day == 59 and slot >= 139 or day == 60 and slot <= 10)
                ) or (idx == 1143 and stamp == "2024/358" and 19 <= slot <= 26):
                    samples.append(
                        {
                            "deck": idx,
                            "date": stamp,
                            "slot": slot,
                            "raw_m3": x[0],
                            "pass_m3": y[0],
                            "head_m3": admitted,
                            "exchange_m3": local,
                            "opening_m3": opening,
                            "out_m3": released,
                            "closing_m3": water,
                            "hill_kg": sum(mass),
                            "out_kg": sum(r[5:10]),
                        }
                    )
            slot = 0
            compare(
                "head_day_m3",
                surface + lateral + tile + (base if allowed else 0),
                inlet,
                4,
                2**-23,
            )
            compare("concentration_kg", p["sediment_kg"], sum(incoming), 4, 2**-23)
            compare("in_kg", sum(incoming), b["hills_kg"])
            compare("out_kg", sum(outgoing), b["outlet_kg"])
            compare(
                "water_day_m3",
                start + inlet + exchange,
                water + outed,
                scale=start + inlet + abs(exchange) + water + outed,
            )
            detached = 0.0
            for k in range(5):
                row, network = next(bed), next(bed)
                assert (row["year"], row["day"], row["element"], row["class"]) == (
                    *date,
                    2,
                    k + 1,
                )
                assert network == dict(row, element=0) and min(row.values()) >= 0
                assert (
                    row["local_hill_kg"] == row["in_hill_kg"]
                    and row["in_channel_kg"] == 0.0
                )
                detached += row["fresh_kg"]
                compare("class_in_kg", incoming[k], row["in_hill_kg"])
                compare(
                    "class_out_kg",
                    outgoing[k],
                    row["out_hill_kg"] + row["out_channel_kg"],
                )
                for origin in ("hill", "channel"):

                    def get(field, row=row, origin=origin):
                        return row[f"{field}_{origin}_kg"]

                    before, after = get("opening"), get("closing")
                    suspended, held = get("opening_suspended"), get("closing_suspended")
                    assert prior.get((origin, k), (0.0, 0.0)) == (before, suspended)
                    prior[origin, k] = after, held
                    fresh = row["fresh_kg"] if origin == "channel" else 0.0
                    compare(
                        "bed_kg", before + get("deposited"), after + get("released")
                    )
                    compare(
                        "origin_kg",
                        before + suspended + get("in") + fresh,
                        after + held + get("out"),
                    )
            compare("fresh_kg", detached, b["detached_kg"])
            assert b["unmet_m3"] >= 0
            daily.append(
                {
                    "raw_m3": original,
                    "surface_m3": surface,
                    "lateral_m3": lateral,
                    "tile_m3": tile,
                    "base_m3": base,
                    "admitted_base_m3": base if allowed else 0.0,
                    "head_m3": inlet,
                    "exchange_m3": exchange,
                    "out_m3": outed,
                    "hill_kg": sum(incoming),
                    "fresh_kg": b["detached_kg"],
                    "out_kg": sum(outgoing),
                    "negative_coeff_days": b["negative_coeff_reaches"],
                    "negative_raw_days": b["negative_raw_reaches"],
                    "unmet_m3": b["unmet_m3"],
                }
            )
            if stamp in selected:
                events.append(
                    dict(
                        deck=idx,
                        date=stamp,
                        **daily[-1],
                        opening_m3=start,
                        closing_m3=water,
                        opening_kg=b["opening_suspended_kg"],
                        closing_kg=b["closing_suspended_kg"],
                    )
                )
        assert not steps.readline() and next(bed, None) is None
    assert len(events) == len(selected)
    sums = {k: math.fsum(r[k] for r in daily) for k in daily[0]}
    totals = dict(
        deck=idx,
        days=len(daily),
        area_m2=area,
        **sums,
        closing_m3=water,
        remaining_substrate_kg=reserve_kg() - sums["fresh_kg"],
        bed_kg=sum(v[0] for v in prior.values()),
        suspended_kg=sum(v[1] for v in prior.values()),
    )
    totals["water_error_m3"] = (
        sums["head_m3"] + sums["exchange_m3"] - sums["out_m3"] - water
    )
    totals["mass_error_kg"] = (
        sums["hill_kg"]
        + sums["fresh_kg"]
        - sums["out_kg"]
        - totals["bed_kg"]
        - totals["suspended_kg"]
    )
    assert totals["remaining_substrate_kg"] >= 0
    print(idx, len(daily), "checked", flush=True)
    return [totals], events, samples, list(maxima.values())


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(7) as pool:
        results = [pool.submit(audit, root, i) for i in CASES_TO_RUN]
        for name, groups in zip(
            ("totals", "events", "slots", "largest"),
            zip(*(job.result() for job in results), strict=True),
            strict=True,
        ):
            rows = [r for group in groups for r in group]
            with (root / (name + ".csv")).open("w") as stream:
                writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
