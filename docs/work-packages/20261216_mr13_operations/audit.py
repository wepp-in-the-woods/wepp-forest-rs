"""Audit full MR-13 histories from the release and the scratch balance probes."""

import ast
import csv
import sys
from math import fsum, isclose
from pathlib import Path

import pyarrow.parquet as pq
from replay import rows
from wq_inlet import loads

parent, revised, extra, probe = map(Path, sys.argv[1:])
eps = 2**-23
pools = [
    "plant",
    "surface",
    "snow",
    "mobile",
    "ammonium",
    "fresh",
    "active_organic",
    "stable_organic",
    "sorbed",
    "fixed",
    "suspended",
    "routed_dissolved",
]
inputs = ["applied", "wet", "dry", "fixation", "residue_added"]
losses = ["residue_removed", "bottom", "denitrification", "volatilization", "decay", "harvest", "grazed"]
links = [
    ("runoff", "surface_in", "pending_dissolved_kg"),
    ("sediment", "sediment_in", "pending_attached_kg"),
    ("lateral_out", "lateral_in", None),
]


def values(path):
    return [{k: float(v) for k, v in r.items()} for r in rows(path)]


def check(a, b):
    assert isclose(a, b, rel_tol=1e-12, abs_tol=1e-15), (a, b)


def audit(folder, multi):
    planes = 3 if multi else 1
    start = 2000 if multi else 2005
    prior = {}
    ledger = values(folder / "daily.csv.ledger")
    terminal = list(loads(ledger))
    assert len(terminal) * planes == len(ledger)
    daily = values(folder / "daily.csv")
    assert len(ledger) == 3 * len(daily)
    max_error = 0.0
    net = [[], [], []]
    for k, r in enumerate(ledger):
        w = daily[k // 3]
        i, s = int(r["ofe"]), int(r["species"])
        assert (i, s) == (k // 3 % planes + 1, k % 3 + 1)
        assert (i, r["year"], r["julian_day"]) == (
            w["ofe"],
            start + w["simulation_year"] - 1,
            w["julian_day"],
        )
        area = r["area_ha"]
        prev = prior.get((i, s))
        if prev:
            assert prev["closing"] == r["opening"]
            if s < 3:
                check(
                    prev["plant"] + r["uptake"] + r["fixation"],
                    r["plant"] + r["harvest"] + r["grazed"] + r["returned"],
                )
        assert 0 <= r["stress"] <= 1
        assert all(r[key] >= 0 for key in pools + inputs + losses)
        check(r["gas"], r["denitrification"] + r["volatilization"])
        check(r["closing"], fsum(r[key] for key in pools))
        if s == 1:
            available = (prev["snow"] if prev else 0.0) + r["wet"] + r["dry"]
            swe = w["snow_water_mm"]
            held = available * swe / (swe + w["liquid_input_mm"]) if swe else 0.0
            assert isclose(held, r["snow"], rel_tol=4 * eps, abs_tol=1e-12)
            if not multi:
                assert isclose(r["wet"], w["precipitation_mm"] * 0.02, rel_tol=2 * eps)
        # Local kg/ha. Exclude transformations within these pools.
        external = [r[key] for key in inputs] + [-r[key] for key in losses] + [-r.get("tile", 0)]
        local = [r["opening"], -r["closing"], *external]
        global_terms = [*external]
        for sent, received, pending in links:
            assert min(r[sent], r[received]) >= 0
            local.extend([r[received], -r[sent]])
            if i == planes:
                global_terms.append(-r[sent])
            old = prev[pending] if pending and prev else 0.0
            new = r[pending] if pending else 0.0
            supplied = ledger[k - 3][sent] * ledger[k - 3]["area_ha"] if i > 1 else 0.0
            check(old + supplied, r[received] * area + new)
            net[s - 1].extend([old, -new])
        err = abs(fsum(local))
        assert err < 1e-10 and err <= 1e-12 * max(1, r["opening"] + sum(r[x] for x in inputs))
        max_error = max(max_error, err)
        net[s - 1].extend(t * area for t in [r["opening"], -r["closing"], *global_terms])
        if i == planes:
            for out, (name, _, _) in zip(terminal[(k // (3 * planes)) * 3 + s - 1][3:], links, strict=True):
                check(out, r[name] * area)
        if s == 3:
            for mass, water in [("surface_in", "surface_runon_mm"), ("runoff", "qofe_mm")]:
                assert r[mass] <= w[water] * 0.01 * (1 + 4 * eps), (folder, k, r[mass], w[water])
        prior[i, s] = r
    errors = list(map(fsum, net))
    for a, terms in zip(errors, net):
        assert abs(a) <= 1e-12 * fsum(map(abs, terms))
    print(folder.name, len(ledger), "maximum kg/ha", max_error, "whole slope kg", errors)
    return ledger


def compare(label, old, new, writer):
    for species in (1, 2, 3):
        a = [x for x in old if x["species"] == species]
        b = [x for x in new if x["species"] == species]
        assert all(
            (x["ofe"], x["year"], x["julian_day"]) == (y["ofe"], y["year"], y["julian_day"])
            for x, y in zip(a, b, strict=True)
        )
        for field in (
            "surface_in",
            "sediment_in",
            "runoff",
            "sediment",
            "bottom",
            "lateral_out",
            "decay",
            "harvest",
            "closing",
        ):

            def kg(x, field=field):
                return x[field] * x["area_ha"]

            def total(data, field=field):
                return fsum(
                    kg(x)
                    for x in data
                    if field != "closing"
                    or (x["year"], x["julian_day"]) == (data[-1]["year"], data[-1]["julian_day"])
                )

            x, y = max(zip(a, b, strict=True), key=lambda pair: abs(kg(pair[0]) - kg(pair[1])))
            writer.writerow(
                [
                    label,
                    species,
                    field,
                    total(a),
                    total(b),
                    int(y["ofe"]),
                    int(y["year"]),
                    int(y["julian_day"]),
                    kg(x),
                    kg(y),
                    abs(kg(x) - kg(y)),
                ]
            )


def stocks(label):
    upstream = None
    lines = (probe / (label + ".log")).read_text().splitlines()
    opening = {int(i): 1000 * float(v) for _, i, v in (x.split() for x in lines if x.startswith("INIT "))}
    prior = {}
    errors = {}
    data = values(probe / (label + ".csv"))
    for line, w in zip((x for x in lines if x.startswith("STOCK ")), data, strict=True):
        _, y, j, i, *x = line.split()
        i = int(i)
        assert (int(y), int(j), i) == (w["simulation_year"], w["julian_day"], w["ofe"])
        soil, snow, carry, held, moving, thaw, pending, trace, tile = map(float, x)
        close = 1000 * fsum([soil, snow, carry, held, moving, thaw])
        incoming = sum(w[t + "_mm"] for t in ("precipitation", "surface_runon", "subsurface_runon"))
        outgoing = sum(
            w[t + "_mm"] for t in ("qofe", "transpiration", "evaporation", "lateral_flow", "deep_percolation")
        )
        err = opening[i] + incoming - close - outgoing - 1000 * (trace + tile)
        # Hourly REAL arithmetic including summation over the soil profile.
        assert abs(err) <= 24 * eps * (opening[i] + incoming + close + outgoing), (label, y, j, i, err)
        errors[y, j, i] = err
        opening[i] = close
        if label == "late" and i > 1 and y == "1" and j in ("180", "181"):
            a = 121.68
            sent = upstream["qofe_mm"] * a * (2 if i == 2 else 1) / 1000
            accepted = w["surface_runon_mm"] * a / 1000
            assert isclose(sent + prior[i], accepted + pending, rel_tol=4 * eps)
        prior[i] = pending
        upstream = w
    print(label, "water error mm", max(errors.items(), key=lambda kv: abs(kv[1])), fsum(errors.values()))
    return lines


def winter(label, lines):
    last = None
    data = pq.read_table(revised / "ice" / label / "interchange/H.wat.parquet").to_pylist()
    soil = []
    snow = []
    swe = 0.0
    for line in lines:
        if line.startswith("OPEN "):
            _, j, opening, cells = line.split(maxsplit=3)
            prev = ast.literal_eval(cells)
            assert abs(sum(prev) - float(opening)) <= 4 * eps * float(opening)
            if soil:
                assert prev[0] == last[0]
        if line.startswith("SOIL "):
            _, j, cells = line.split(maxsplit=2)
            last = ast.literal_eval(cells)
            soil.append(sum(prev) - sum(last))
            assert abs(soil[-1]) <= 4 * eps * sum(prev)
            prev = last
        if line.startswith("PACK "):
            _, j, h, p, close, out = line.split()
            snow.append(swe + float(p) - float(close) - float(out))
            assert abs(snow[-1]) <= 4 * eps * (swe + float(p))
            swe = float(close)
            if h == "24":
                r = data[int(j) - 1]
                assert isclose(swe * 1000, r["Snow-Water"], rel_tol=2 * eps)
                assert isclose(last[0] * 1000, r["frozwt"], rel_tol=4 * eps)
            if len(snow) == 72:
                break
    assert len(soil) == len(snow) == 72
    print(label, "max hourly soil and pack errors mm", max(map(abs, soil)) * 1000, max(map(abs, snow)) * 1000)


def residue(lines, ledger):
    day = [r for r in ledger if r["year"] == 2005 and r["julian_day"] == 237]
    records = {
        x.split()[0]: x.split()[2:] for x in lines if x.startswith(("PRE 237 ", "POST 237 ", "DECAY 237 "))
    }
    shoot, surface, root, dead, buried = map(float, records["PRE"][:5])
    plant, end, live, roots, below = map(float, records["POST"])
    a, b = map(float, records["DECAY"])
    previous = ledger[235 * 3 : 236 * 3]
    assert records["PRE"][5] == f"Some({min(r['stress'] for r in previous)})"
    assert plant == live == 0 and buried == below
    assert abs(shoot + surface - end - 0.02842667) <= 4 * eps * (shoot + surface)
    assert abs(dead + root - roots) <= 4 * eps * roots
    for prev, r in zip(previous[:2], day[:2]):
        check(prev["plant"], r["returned"] + r["harvest"])
        # Senesced tissue is already on the surface. Roots go to fresh soil.
        shoot_share = 1 - root / (prev["biomass_kg_ha"] / 10000 - 0.02842667)
        predicted = prev["surface"] * b / a + r["returned"] * shoot_share
        assert isclose(predicted, r["surface"], rel_tol=4 * eps)
    if day[2]["applied"]:
        check(day[2]["decay"], 0.5)
        assert day[2]["runoff"] > 0 and day[2]["sediment"] > 0
    else:
        # Delaying the same spray leaves only the decayed initial parent.
        assert day[2]["runoff"] + day[2]["sediment"] <= day[2]["opening"]
        check(ledger[237 * 3 + 2]["decay"], 0.5)
    print("dry shoot remainder, root transfer kg/m²", end - surface, roots - dead)


with (extra / "comparison.csv").open("w", newline="") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "case",
            "species",
            "field",
            "parent_kg",
            "revised_kg",
            "ofe",
            "year",
            "julian",
            "parent_day_kg",
            "revised_day_kg",
            "max_abs_kg",
        ]
    )
    for label in ("harvest", "later", "late"):
        rel = Path("cases", "multi" if label == "late" else "annual", label)
        ledger = audit(revised / rel, label == "late")
        compare(label, values(parent / rel / "daily.csv.ledger"), ledger, writer)
        lines = stocks(label)
        if label != "late":
            residue(lines, ledger)
for name in ("dose", "calendar", "terminal", "overlap", "noon", "leap"):
    audit(extra / name, True)
for name in ("dry", "thaw"):
    winter(name, stocks(name))
