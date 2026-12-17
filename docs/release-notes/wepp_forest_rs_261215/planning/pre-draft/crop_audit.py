"""Rebuild field and chemistry outputs independently from the original printed records."""

import csv
import datetime as dt
import re
import sys
from collections import defaultdict
from math import fsum, isclose
from pathlib import Path
from statistics import mean, median

hill, field = (Path(arg).resolve() for arg in sys.argv[1:])
hill = hill / "wq"
district = Path(__file__).parent / "data"
D = dt.date


def stamp(r):
    return D(*(int(r[n]) for n in ["year", "month", "day"]))


def ledger(case, ver, species="1"):
    with (hill / case / ver / "ledger.csv").open() as f:
        return {
            stamp(r): {k: float(v) for k, v in r.items()}
            for r in csv.DictReader(f)
            if r["species"] == species and r["ofe"] == "1"
        }


def layers(case, ver):
    by = defaultdict(list)
    if ver == "beta":
        with (hill / case / ver / "runs/p2.wq.dailyChemicals.txt").open() as f:
            names = next(f).split()
            assert names[26:31] == [
                "NITRATE-N",
                "AMMONIUM-N",
                "FRESH-N",
                "ACTIVE-N",
                "STABLE-N",
            ]
            assert names[24] == "TEMPERATURE" and names[7] == "BOTTOM-DEPTH"
            next(f)
            for s in f:
                if not s.strip():
                    continue
                y, m, d, e, j = map(int, s[:37].split())
                date = D(y, m, d)
                assert e == 1 and j == 1 + len(by[date])
                by[date].append(
                    (
                        float(s[62:77]),
                        float(s[340:354]),
                        float(s[372:384]),
                        float(s[384:397]),
                        float(s[397:407]),
                        float(s[407:418]),
                        float(s[418:429]),
                    )
                )
    else:
        with (field / case / "layers.csv").open() as f:
            for r in csv.DictReader(f):
                if r["species"] != "1":
                    continue
                d = stamp(r)
                assert r["ofe"] == "1" and int(r["layer"]) == len(by[d]) + 1
                by[d].append(
                    tuple(
                        float(r[k])
                        for k in [
                            "bottom_mm",
                            "temp_c",
                            "mobile",
                            "ammonium",
                            "fresh",
                            "active_organic",
                            "stable_organic",
                        ]
                    )
                )
    return by


def integrate(ls, bot, top=0, what=2):
    depth = 0
    total = 0
    for row in ls:
        assert row[0] > depth
        total += (
            row[what] * max(0, min(row[0], bot) - max(depth, top)) / (row[0] - depth)
        )
        depth = row[0]
    assert depth >= bot - 0.001, (depth, bot)
    return total


def yields(case, ver, le):
    grain = [(d, r["harvest"]) for d, r in le.items() if r["harvest"] > 0]
    if ver == "beta":
        rows = [
            (int(c), int(day), float(x))
            for c, day, x in re.findall(
                r"Crop Type #\s+(\d+) Date =\s+(\d+) OFE #\s+1\s+yield=\s*([0-9.]+)",
                (hill / case / ver / "output/yield.txt").read_text(),
            )
        ]
    else:
        rows = [
            (int(r["crop_type"]), int(r["julian_day"]), float(r["harvested_kg_m2"]))
            for r in csv.DictReader((field / case / "crop.csv").open())
            if r["operation"] == "grain"
        ]
    assert len(grain) == len(rows), (grain, rows)
    result = []
    for (date, hn), (crop, day, mass) in zip(grain, rows):
        assert day == date.timetuple().tm_yday, (date, day)
        result.append(
            (date, crop, mass * 10000, mass * 10000 / (52.2 * 1.12085116), hn)
        )
    return result


def close(a, b):
    return isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-11)


def reconcile_fields():
    rows = list(csv.DictReader((district / "fields.csv").open()))
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["site"], r["version"]].append(r)
    bad = []
    for (site, ver), data in grouped.items():
        le = ledger(site, ver)
        prof = layers(site, ver)
        cp = yields(site, ver, le)
        if site == "wilke-season":
            for sample in csv.DictReader((district / "wilke_daily.csv").open()):
                expected = fsum(
                    layer[2] for layer in prof[D.fromisoformat(sample["date"])]
                )
                assert close(expected, sample[ver + "_nitrate_kg_N_ha"])
        perday = {row[0]: row for row in cp}
        for r in data:
            period, q = r["period"], r["quantity"]
            n = 1
            if period in ("winter", "spring", "March"):
                window = [t for t in cp if t[1] == (1 if period == "winter" else 2)][
                    -5:
                ]
                n = len(window)
                if q == "mean_grain_N":
                    value = mean(t[4] for t in window)
                elif q == "mean_wheat_yield":
                    value = mean(t[3] for t in window)
                else:
                    assert q == "median_nitrate_to_1500mm"
                    value = median(
                        integrate(
                            prof[(D(t[0].year, 3, 15) if period == "March" else t[0])],
                            1500,
                        )
                        for t in window
                    )
            elif q == "mean_top_100mm_temp":
                days = [
                    p[0][1]
                    for d, p in prof.items()
                    if D(2017, 5, 5) <= d <= D(2017, 8, 29)
                ]
                n = len(days)
                value = mean(days)
            else:
                d = D.fromisoformat(period)
                if q in ("grain_N", "grain_mass", "wheat_yield"):
                    row = perday[d]
                    if row[1] == 3 and q == "wheat_yield":
                        bad.append(("peas", r))
                        continue
                    value = row[{"grain_mass": 2, "grain_N": 4, "wheat_yield": 3}[q]]
                elif q == "nitrate_0_to_2ft":
                    value = integrate(prof[d], 609.6)
                elif q == "nitrate_2_to_4ft":
                    value = integrate(prof[d], 1219.2, 609.6)
                else:
                    assert q.startswith("nitrate_to_") and q.endswith("mm"), q
                    value = integrate(prof[d], float(q[11:-2]))
            if not close(value, r["value"]) or n != int(r["n"]):
                bad.append(("numeric", r, value, n))
    assert not bad and len(rows) == 1638, bad[:3]
    print(
        "field rows",
        len(rows),
        "pea tags",
        sum(e[0] == "peas" for e in bad),
        "numeric errors",
        [e for e in bad if e[0] == "numeric"][:5],
    )


def reconcile_chemistry():
    rows = list(csv.DictReader((district / "chemistry.csv").open()))
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["case"]].append(r)
    bad = []
    for case, data in grouped.items():
        budgets = []
        for ver in ("beta", "rust"):
            with (hill.parent / case / ver / "ledger.csv").open() as f:
                source = defaultdict(dict)
                for r in csv.DictReader(f):
                    source[(r["ofe"], r["species"])][stamp(r)] = r
                budgets.append(source)
        assert budgets[0].keys() == budgets[1].keys()
        for r in data:
            a, b = (m[(r["ofe"], r["species"])] for m in budgets)
            assert a.keys() == b.keys()
            q = r["quantity"]
            keys = sorted(a)
            if q == "opening":
                keys = keys[:1]
            vals = [
                (
                    abs(float(a[d][q]) - float(b[d][q])),
                    d,
                    float(a[d][q]),
                    float(b[d][q]),
                )
                for d in keys
            ]
            biggest = max(vals, key=lambda v: v[0])
            first = next((v for v in vals if v[0] != 0), None)
            agg = (lambda seq: seq[-1]) if q in ("opening", "closing") else fsum
            checks = {
                "days": len(keys),
                "beta": agg([v[2] for v in vals]),
                "rust": agg([v[3] for v in vals]),
                "max_abs": biggest[0],
                "beta_at_max": biggest[2],
                "rust_at_max": biggest[3],
            }
            if first:
                checks.update(beta_first=first[2], rust_first=first[3])
            for k, v in checks.items():
                if not r[k] or not close(v, r[k]):
                    bad.append((case, q, k, v, r[k]))
            if biggest[1].isoformat() != r["max_date"]:
                bad.append((case, q, "max_date", biggest[1], r["max_date"]))
            if (first[1].isoformat() if first else "") != r["first_printed_difference"]:
                bad.append((case, q, "first", first, r["first_printed_difference"]))
    assert not bad and len(rows) == 770, bad[:3]
    assert all(
        r["basis"] == r["quantity"]
        for r in rows
        if r["quantity"] in ("opening", "closing")
    )
    print(
        "chemistry rows",
        len(rows),
        "opening marked closing",
        sum(r["quantity"] == "opening" and r["basis"] == "closing" for r in rows),
        "numeric errors",
        len(bad),
        bad[:6],
    )


if __name__ == "__main__":
    reconcile_fields()
    reconcile_chemistry()
