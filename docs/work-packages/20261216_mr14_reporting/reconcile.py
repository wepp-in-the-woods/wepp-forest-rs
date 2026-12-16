"""Reconstruct MR-14 reports from dated deliveries. Run after audit.py."""

import ast
import csv
import datetime as dt
import re
import sys
from itertools import groupby
from math import fsum, ulp
from pathlib import Path
from struct import pack, unpack

from audit import date, rows, table

EPS = 2**-23
HALF = 0.5e-9  # HBP scaled scalars
WIDTH = 372.4
AREA = WIDTH * 248.9
CLASSES = range(5)


def real(x):
    return unpack("f", pack("f", float(x)))[0]


def check(a, b, rel=144 * 8 * 2**-52, extra=0):
    # Default covers eight double operations per routing interval.
    assert abs(a - b) <= extra + rel * max(abs(a), abs(b)), (a, b, extra)


def fields(line):
    return dict(re.findall(r"(\w+)=(\[.*?\]|\S+)", line))


def vector(line, key):
    return ast.literal_eval(line[key + "_kg"])


def dated(report, days, hill=False):
    assert list(map(date, report)) == days
    for r, (y, j) in zip(report, days, strict=True):
        d = dt.date(y, 1, 1) + dt.timedelta(days=j - 1)
        assert (r["month"], r["day_of_month"], r["water_year"]) == (d.month, d.day, y + (d.month >= 10))
        if "sim_day_index" in r:
            assert r["sim_day_index"] == (d - dt.date(2020, 1, 1)).days + 1
        if "simulation_year" in r:
            assert r["simulation_year"] == (y - 2019 if "element_id" in r else y)
        if hill:
            assert r["wepp_id"] == r.get("ofe_id", 1) == 1
    return dict(zip(days, report, strict=True))


def hills(folder, days):
    def hill(name):
        return table(folder, "output/interchange/H." + name).to_pylist()

    def view(name, keys):
        data = rows(folder / (name + ".csv"))
        assert [(int(r["simulation_year"]) + 2019, int(r["julian_day"])) for r in data] == keys
        return dict(zip(keys, data, strict=True))

    wat = dated(hill("wat"), days, True)
    dated(hill("soil"), days, True)
    physical = dated(hill("pass"), days, True)
    storms = [k for k in days if wat[k]["Q"] > 0]
    scheduled = [k for k in days if k in storms or wat[k]["day_of_month"] in (1, 15)]
    daily, element, outlet = view("daily", days), view("element", scheduled), view("outlet", storms)
    ebe = dated(hill("ebe"), storms, True)
    sparse = dated(hill("element"), scheduled, True)
    bins = {k: list(g) for k, g in groupby(rows(folder / "bins.csv"), date)}
    assert list(bins) == storms
    records = {date(r): r for r in rows(folder / "records.csv") if date(r) in wat}
    exported, mobile, deposited = ([0.0] * 5 for _ in range(3))
    largest = []
    stored = {"retained_m": 0.0, "mobile_m": 0.0}
    assert [wat[k]["P"] for k in days[:2]] == [real(3.6), real(5.6)]
    check(fsum(wat[k]["P"] for k in days), 9.2 + (200 if folder.name == "stop" else 240), EPS)

    for key, b, i in zip(days, rows(folder / "boundary.csv"), rows(folder / "inlet.csv"), strict=True):
        assert date(b) == key == date(i) and (i["hill"], i["element"]) == ("1", "2")
        d, w, p, r = daily[key], wat[key], physical[key], records[key]
        assert d["ofe"] == "1" and w["Area"] == AREA
        for src, col in zip(
            (
                "precipitation",
                "runoff",
                "snow_water",
                "lateral_flow",
                "liquid_input",
                "transpiration",
                "deep_percolation",
                "surface_runon",
                "subsurface_runon",
                "qofe",
            ),
            ("P", "Q", "Snow-Water", "latqcc", "RM", "Ep", "Dp", "UpStrmQ", "SubRIn", "QOFE"),
            strict=True,
        ):
            check(real(d[src + "_mm"]), w[col], 2 * EPS if src == "qofe" else 0)
        check(real(d["evaporation_mm"]), w["Es"] + w["Er"], 4 * EPS)
        check(real(d["soil_water_total_mm"]), w["SoilWaterTotal"], 12 * EPS)
        check(w["Q"] * AREA / 1000, p["runvol"], 4 * EPS)
        check(w["latqcc"] * AREA / 1000, p["sbrunv"], 4 * EPS)
        for src, col in [("surface_m3", "runvol"), ("lateral_m3", "sbrunv"), ("baseflow_m3", "gwbfv")]:
            assert real(b[src]) == p[col]
            check(p[col], float(r[src]), 2**-52, HALF)
        check(p["gwdsv"], float(r["seep_m3"]), 2**-52, HALF)
        kg = float(b["sediment_kg"])
        check(kg, float(d["sed_leave_kg_m"]) * WIDTH)
        check(kg, float(i["sediment_kg"]), extra=HALF * sum(p[f"sedcon_{k + 1}"] for k in CLASSES))
        if key in sparse:
            e = sparse[key]
            assert d == element[key]
            for name, col in [
                ("precipitation_mm", "Precip"),
                ("runoff_mm", "Runoff"),
                ("peak_mm_h", "PeakRO"),
                ("rill_width_m", "RilWid"),
                ("sed_leave_kg_m", "SedLeave"),
            ]:
                check(float(d[name]), e[col], 2 * EPS)
            check(e["PeakRO"] * e["EffDur"], e["Runoff"], 4 * EPS)
        if key not in storms:
            assert kg == p["tdet"] == p["tdep"] == p["peakro"] == 0
            continue
        y, j = key
        log = (folder / f"trace-{y - 2019}-{j}.csv.log").read_text().splitlines()
        snapshot = fields(next(l for l in log if "event_clock_s=" in l))
        assert int(snapshot["event_clock_s"]) == w["sim_day_index"] * 86400
        start = next(l for l in log if "opening_surface=" in l)
        for label, amount in stored.items():
            assert float(re.search(label + r": ([^, }]+)", start)[1]) == amount

        def hourly(name, log=log):
            return ast.literal_eval(next(fields(l)[name] for l in log if name + "=" in l))

        net = fsum(hourly("hourly_net_rain_m")) + fsum(stored.values())
        stored = {k: float(snapshot[k]) for k in stored}
        check(
            net,
            fsum(hourly("hourly_soil_m")) + fsum(hourly("hourly_outlet_m")) + fsum(stored.values()),
            4 * EPS,
        )
        packets = [fields(l) for l in log if l.startswith("sediment ")]
        load = bins[key]
        assert [int(x["end_s"]) for x in load] == list(range(600, 86401, 600))
        support = [int(x["end_s"]) for x in load if float(x["m3"])]
        mineral = [int(x["end_s"]) for x in load if any(float(x[f"c{k + 1}"]) for k in CLASSES)]
        assert mineral == support
        if j in (59, 365, 366):
            assert support == [85200, 85800, 86400]
        else:
            assert support[0] == 600 and support[-1] <= 3600
        water = []
        for h in range(24):
            group = load[6 * h : 6 * h + 6]
            water.append(fsum(float(x["m3"]) for x in group))
            check(water[-1], float(group[0]["hour_m3"]))
            check(water[-1], hourly("hourly_outlet_m")[h] * AREA, 4 * EPS)
            mass = fsum(float(x[f"c{k + 1}"]) for k in CLASSES for x in group)
            check(mass, float(group[0]["hour_kg"]))
            check(mass, fsum(sum(vector(t, "exported")) for t in packets if int(t["hour"]) == h + 1))
        check(fsum(water), p["runvol"])
        check(max(water) / 3600, p["peakro"])
        check(max(water) / AREA * 1000, sparse[key]["PeakRO"], 4 * EPS)
        check(p["dur"], fsum(water) * 3600 / max(water))
        assert p["dur"] == float(load[0]["duration_s"])
        check(p["dur"], sparse[key]["EffDur"] * 3600, 4 * EPS)
        event = ebe[key]
        assert event["Runoff"] == w["Q"] == real(outlet[key]["runoff_mm"])
        assert event["Precip"] == w["P"] and event["Sed.Del"] == float(outlet[key]["sed_delivery_kg_m"])
        check(event["Av-det"] * event["Det-Len"] * WIDTH, p["tdet"])
        check(-event["Av-dep"] * event["Dep-Len"] * WIDTH, p["tdep"])
        check(float(r["dep_kg"]), p["tdep"], extra=HALF)
        check(float(r["det_kg"]), kg + p["tdep"], extra=HALF)
        largest.append((abs(float(r["det_kg"]) - p["tdet"]), key))
        for k, frac in enumerate(("clot", "slot", "saot", "laot", "sdot")):
            sent = fsum(float(x[f"c{k + 1}"]) for x in load)
            check(sent, p[f"sedcon_{k + 1}"] * p["runvol"])
            check(sent, kg * p[frac])
            exported[k] += sent
            check(mobile[k], vector(packets[0], "opening")[k])
            for t in packets:
                check(mobile[k], vector(t, "opening")[k])
                deposited[k] += vector(t, "deposited")[k]
                check(
                    mobile[k] + vector(t, "interrill")[k] + vector(t, "rill")[k],
                    sum(vector(t, a)[k] for a in ("deposited", "closing", "exported")),
                    32 * (1 + int(t["steps"])) * 2**-52,
                )
                mobile[k] = vector(t, "closing")[k]
            check(mobile[k], vector(snapshot, "mobile")[k])
            check(deposited[k], vector(snapshot, "bed")[k])
        print(key, "hill kg detached, deposited, exported, mobile", p["tdet"], p["tdep"], kg, sum(mobile))
    final = fields((folder / "daily.csv.log").read_text())
    for label, amount in stored.items():
        assert float(final.get(label, 0)) == amount
    assert float(final.get("pending_rain_m", 0)) == (0.04 if folder.name == "stop" else 0.0)
    for k, r in enumerate(hill("loss")):
        assert r["Class"] == k + 1
        check(r["In Flow Exiting"], exported[k] / fsum(exported))
        check(vector(final, "bed")[k], deposited[k])
    print(
        "largest daily kg bridge",
        max(largest),
        "period physical/completed/export kg",
        fsum(r["tdet"] for r in physical.values()),
        fsum(float(r["det_kg"]) for r in records.values()),
        fsum(exported),
    )
    return records, bins


def channel(folder, days, records, bins):
    for f in (folder / "peak/interchange").glob("*.parquet"):
        assert f.read_bytes() == (folder / "quiet/interchange" / f.name).read_bytes(), f

    def data(name):
        return dated(table(folder, "peak/interchange/" + name).to_pylist(), days)

    wb, soil, series, ebe = map(data, ("chanwb", "chnwb", "chan.out", "ebe_pw0"))
    budget = rows(folder / "peak/sediment_budget.csv")
    bed = [r for r in rows(folder / "peak/bed_storage.csv") if r["element"] == "2"]
    samples = iter(table(folder, "steps/interchange/chan.out").to_pylist()) if folder.name == "full" else None
    held = {}
    storage = opening = 0.0
    totals = {}
    error = []
    first, last = None, None
    with (folder / "peak/sediment_steps.csv").open() as stream:
        for n, (key, b, (day, group)) in enumerate(
            zip(days, budget, groupby(csv.DictReader(stream), date), strict=True)
        ):
            assert day == key == date(b)
            r, c, e = wb[key], soil[key], ebe[key]
            assert r["Elmt_ID"] == e["element_id"] == series[key]["Elmt_ID"] == 2
            assert r["Chan_ID"] == c["wepp_id"] == series[key]["Chan_ID"] == 1
            assert e["peak_runoff"] == series[key]["Peak_Discharge (m^3/s)"]
            assert e["runoff_volume"] == r["Outflow (m^3)"] and e["precip"] == c["P (mm)"] == 0
            inlet = records[key]
            assert r["Inflow (m^3)"] == real(real(inlet["surface_m3"]) + real(inlet["lateral_m3"]))
            assert r["Baseflow (m^3)"] == float(inlet["baseflow_m3"]) == 0
            assert float(b["water_residual_m3"]) == r["Balance (m^3)"]
            check(float(inlet["interval_sed_kg"]), float(b["hills_kg"]))
            area = c["Area (m^2)"]
            check(c["Surf (mm)"] * area / 1000, r["Storage (m^3)"])
            check(c["UpStrmQ (mm)"] * area / 1000, r["Inflow (m^3)"])
            check(
                c["Q (mm)"] * area / 1000,
                r["Inflow (m^3)"] - r["Loss (m^3)"],
                extra=4 * EPS * r["Inflow (m^3)"],
            )
            steps = list(group)
            assert [int(s["end_s"]) for s in steps] == list(range(600, 86401, 600))
            assert all(s["element"] == "2" for s in steps)
            start = storage
            for t, s in enumerate(steps):
                assert float(s["opening_m3"]) == storage
                supply = float(s["supply_m3"])
                mean = float(s["mean_m3_s"])
                if samples:
                    # Only zero-peak dates compress to one point.
                    if t == 0 or e["peak_runoff"]:
                        point = next(samples)
                        assert date(point) == key and point["Elmt_ID"] == 2
                        assert point["Time (s)"] == ((t + 1) * 600 if e["peak_runoff"] else 86400)
                    q = point["Peak_Discharge (m^3/s)"]
                    assert mean == (opening + q) / 2
                    opening = q
                check(
                    storage + supply,
                    float(s["closing_m3"]) + mean * 600,
                    extra=8 * ulp(max(abs(storage), abs(supply))),
                )
                storage = float(s["closing_m3"])
                if any(float(s[f"class{k + 1}_kg"]) for k in CLASSES):
                    assert mean > 0
                    last = key, s["end_s"]
                    first = first or last
            assert real(storage) == r["Storage (m^3)"]
            volume = fsum(float(s["mean_m3_s"]) * 600 for s in steps)
            assert real(volume) == e["runoff_volume"]
            residual = fsum([start, r["Inflow (m^3)"], -r["Loss (m^3)"], -volume, -storage])
            error.append((abs(residual), key, residual))
            scale = start + abs(r["Loss (m^3)"]) + r["Inflow (m^3)"] + storage + volume
            assert abs(residual) <= 8 * EPS * scale + 2**-149 * 144
            check(residual, r["Balance (m^3)"], extra=8 * EPS * scale + 2**-149 * 144)
            masses, fresh, releases, deposition = [], [], [], []
            for k in CLASSES:
                x = bed[5 * n + k]
                assert date(x) == key and int(x["class"]) == k + 1
                v = {a: float(z) for a, z in x.items()}
                hill = fsum(float(a[f"c{k + 1}"]) for a in bins.get(key, []))
                check(hill, v["local_hill_kg"])
                fresh.append(v["fresh_kg"])
                for origin in ("hill", "channel"):

                    def stock(name, v=v, origin=origin):
                        return v[f"{name}_{origin}_kg"]

                    old, susp = held.get((k, origin), (0.0, 0.0))
                    assert (old, susp) == (stock("opening"), stock("opening_suspended"))
                    new, rem = stock("closing"), stock("closing_suspended")
                    release, settled = stock("released"), stock("deposited")
                    incoming = hill if origin == "hill" else v["fresh_kg"]
                    check(old + settled, new + release)
                    check(susp + incoming + release, settled + stock("out") + rem, extra=144 * ulp(0.0))
                    assert 0 <= stock("out_stored") <= stock("out")
                    held[k, origin] = new, rem
                    releases.append(release)
                    deposition.append(settled)
                masses.append(fsum(float(s[f"class{k + 1}_kg"]) for s in steps))
                check(masses[-1], v["out_hill_kg"] + v["out_channel_kg"], extra=144 * ulp(0.0))
            check(fsum(fresh), float(b["detached_kg"]))
            check(fsum(releases), float(b["released_kg"]))
            check(fsum(deposition), float(b["deposited_kg"]))
            check(fsum(masses), e["sediment_yield"])
            check(fsum(masses), float(b["outlet_kg"]))
            totals[key] = (volume, fsum(fresh), r["Inflow (m^3)"], c["latqcc (mm)"] * area / 1000, *masses)
    if samples:
        assert next(samples, None) is None
    fallback = [fields(l) for l in (folder / "quiet.txt.log").read_text().splitlines() if "class=" in l]
    assert len(fallback) == 5
    for k, x in enumerate(fallback):
        assert int(x["channel_element"]) == 2 and int(x["class"]) == k + 1
        for origin in ("hill", "channel"):
            assert held[k, origin] == tuple(float(x[f"{name}_{origin}_kg"]) for name in ("bed", "suspended"))
    assert first == ((2020, 59), "85800")
    if folder.name == "stop":
        assert last == ((2021, 365), "86400")
    print(
        "outlet first/last", first, last, "max and net water residual m3", max(error), fsum(x[2] for x in error)
    )
    print("terminal water m3, bed and suspension kg", storage, *map(fsum, zip(*held.values())))
    return totals, area


def loss(folder, records, totals, reach_area):
    hill_area = real(AREA)
    area = real(hill_area + reach_area) / 10000
    years = sorted({y for y, _ in totals})
    for y in [*years, None]:

        def report(name, y=y):
            prefix = "loss_pw0." + ("all_years." if y else "")
            t = table(folder, "peak/interchange/" + prefix + name)
            if not y:
                assert int(t.schema.metadata[b"average_years"]) == len(years)
            return [r for r in t.to_pylist() if r.get("year") == y]

        days = [key for key in totals if not y or key[0] == y]
        count = 1 if y else len(years)

        def hill(key, days=days):
            return fsum(float(records[d][key]) for d in days)

        vol, fresh, inlet, lateral, *masses = map(fsum, zip(*(totals[d] for d in days)))
        delivered = fsum(masses)
        det = hill("det_kg")
        (h,) = report("hill")
        (c,) = report("chn")
        assert h["wepp_id"] == c["chn_enum"] == 1 and c["wepp_id"] == 2
        check(h["Hillslope Area"], hill_area / 10000)
        for label, col in zip(
            ("Runoff Volume", "Subrunoff Volume", "Baseflow Volume", "Soil Loss", "Sediment Deposition"),
            ("surface_m3", "lateral_m3", "baseflow_m3", "det_kg", "dep_kg"),
            strict=True,
        ):
            check(h[label], hill(col) / count)
        check(
            h["Sediment Yield"],
            hill("interval_sed_kg") / count,
            extra=HALF * sum(records[d]["kind"] == "Event" for d in days),
        )
        check(c["Discharge Volume"], vol / count, EPS)
        check(c["Soil Loss"], fresh / count)
        check(c["Sediment Yield"], delivered / 1000 / count)
        check(c["Upland Charge"], inlet / count)
        check(c["Subsuface Flow Volume"], lateral / count)
        if not y:
            check(c["Contributing Area"], area)
        for k, particle in zip(CLASSES, report("class_data"), strict=True):
            assert particle["Class"] == k + 1
            check(particle["Fraction In Flow Exiting"], masses[k] / delivered)
        out = [r["value"] for r in report("out") if r["value"] is not None]
        expected = [
            area,
            0.0,
            0.0,
            vol / count,
            det / 1000 / count,
            fresh / 1000 / count,
            delivered / 1000 / count,
            delivered / 1000 / area / count,
            delivered / (det + fresh),
        ]
        for i, (a, b) in enumerate(zip(out, expected, strict=True)):
            check(a, b, EPS if i == 3 else len(days) * 2**-52)
        print(
            y or "period",
            "hill runoff m3, reach m3, outlet kg, ratio",
            hill("surface_m3"),
            vol,
            delivered,
            out[-1],
        )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    cold = fields((root / "stop/cold.txt.log").read_text())
    snow = table(root, "cold-pq/interchange/chnwb").to_pylist()[-1]["Snow Water (mm)"]
    check(snow, 3.0, 4 * EPS)
    check(1000 * float(cold["snow_water_m"]), snow, EPS)
    assert (
        real(cold["storage_m3"]) == table(root, "cold-pq/interchange/chanwb").to_pylist()[-1]["Storage (m^3)"]
    )
    for label in ("stop", "full"):
        folder = Path(sys.argv[1]) / label
        dates = list(map(date, rows(folder / "inlet.csv")))
        records, bins = hills(folder, dates)
        totals, area = channel(folder, dates, records, bins)
        loss(folder, records, totals, area)
