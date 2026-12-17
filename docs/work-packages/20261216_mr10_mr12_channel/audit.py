"""Reconstruct balances from the CSV and Parquet outputs in one-reach controls."""
import csv
import datetime as dt
import math
import sys
from pathlib import Path

import pyarrow.parquet as pq

from grand_lake import read

real, double = 2**-23, 2**-52


def audit(folder):
    def table(name):
        return pq.read_table(folder / "interchange" / (name + ".parquet")).to_pylist()

    days = table("chanwb")
    soil = table("chnwb")
    budget = read(folder / "sediment_budget.csv")
    bed = [r for r in read(folder / "bed_storage.csv") if int(r["element"]) == 0]
    n = 731 if folder.parent.name == "calendar" else 365
    assert len(days) == len(budget) == len(soil) == n and len(bed) == 5*n
    maximum = {}
    prior = {}

    def check(name, a, b, limit):
        assert abs(a-b) <= limit, (name, date, a, b, limit)
        maximum[name] = max(maximum.get(name, 0), abs(a-b))

    def stock(row):
        return sum(row[k+" (mm)"] for k in ("Total Soil Water", "frozwt"))

    start = dt.date(2020 if n == 731 else 1, 1, 1)
    water = 0.
    with (folder / "sediment_steps.csv").open() as stream:
        steps = csv.DictReader(stream)
        for i, (d, s, b) in enumerate(zip(days, soil, budget, strict=True)):
            current = start + dt.timedelta(days=i)
            date = current.year, current.timetuple().tm_yday
            assert date == (d["year"], d["julian"]) == (s["year"], s["julian"])
            assert date == (int(b["year"]), int(b["day"]))
            inflow, out, loss, end = (d[k+" (m^3)"] for k in ("Inflow", "Outflow", "Loss", "Storage"))
            bound = 144 * real * (water + inflow + abs(loss) + end + out) + 144*600*2**-149
            check("reach_m3", water + inflow, end + out + loss, bound)
            surface = (s["UpStrmQ (mm)"] - s["QOFE (mm)"]) * s["Area (m^2)"] / 1000
            check("exchange_m3", surface, loss - (inflow-s["UpStrmQ (mm)"]*s["Area (m^2)"]/1000), bound)
            # STMTIM applies the 0.1 mm trace test to each source.
            # These four unsplit cold sources are the only omissions.
            trace = 0.1 if folder.parent.name == "first" and i+1 in (56,337,348,356) else 0.
            snow = soil[i-1]["Snow Water (mm)"] if i else 0.
            gross = snow+s["P (mm)"]
            check("snow_mm", gross, trace+s["Snow Water (mm)"]+s["RM (mm)"], 24*4*real*gross)
            if i:
                supply = stock(soil[i-1]) + sum(s[k+" (mm)"] for k in ("RM", "UpStrmQ", "SubRIn"))
                used = stock(s) + sum(s[k+" (mm)"] for k in ("QOFE", "Ep", "Es", "Er", "Dp", "latqcc"))
                check("soil_mm", supply, used, 24*4*real*supply)
            masses = [0.]*5
            exported = 0.
            for j in range(144):
                r = {k: float(x) for k,x in next(steps).items()}
                assert (r["year"], r["day"]) == date and r["end_s"] == 600*(j+1)
                assert r["opening_m3"] == water and min(r.values()) >= 0.
                supplied = water + r["supply_m3"]
                water = r["closing_m3"]
                v = 600*r["mean_m3_s"]
                exported += v
                check("step_m3", supplied, water+v, 4*double*supplied)
                for k in range(5):
                    kg = r[f"class{k+1}_kg"]
                    assert v > 0 or kg == 0
                    masses[k] += kg
            check("out_m3", exported, out, bound)
            check("store_m3", water, end, bound)
            for k, kg in enumerate(masses, 1):
                r = {key: float(v) for key,v in bed[5*i+k-1].items()}
                assert (r["year"], r["day"], r["class"]) == (*date, k)
                check("out_kg", kg, r["out_hill_kg"]+r["out_channel_kg"], 4*144*double*kg)
                for origin in ("hill", "channel"):
                    def get(field):
                        return r[f"{field}_{origin}_kg"]
                    before, after = get("opening"), get("closing")
                    suspended, held = get("opening_suspended"), get("closing_suspended")
                    assert prior.get((origin,k), (0.,0.)) == (before,suspended)
                    prior[origin,k] = after,held
                    new = r["fresh_kg"] if origin == "channel" else 0.
                    total = before + get("deposited")
                    check("bed_kg", total, after+get("released"), 4*144*double*total)
                    available = before+suspended+get("in")+new
                    check("origin_kg", available, after+held+get("out"), 4*144*double*available)
            check("budget_kg", sum(masses), float(b["outlet_kg"]), 4*144*double*sum(masses))
            assert float(b["unmet_m3"]) >= 0.
        assert next(steps, None) is None
    if n == 365:
        # At recovery a 600 s discharge smaller than one REAL subnormal
        # is unrepresentable. Allow one such final interval per endpoint.
        assert water < 2*600*2**-149
    print(folder.parent.name, folder.name, "maximum", maximum, "closing m3", water)
    print("totals", {k:math.fsum(float(b[k]) for b in budget) for k in
                     ("hills_kg","detached_kg","deposited_kg","released_kg","outlet_kg","unmet_m3")})
    return days, budget


def compare(old, new, label):
    for field, a, b in [
        ("out m3", *[[r["Outflow (m^3)"] for r in rows] for rows in [old[0], new[0]]]),
        ("out kg", *[[float(r["outlet_kg"]) for r in rows] for rows in [old[1], new[1]]]),
    ]:
        j = max(range(len(a)), key=lambda i: abs(a[i]-b[i]))
        print(label, field, "first", next((i+1 for i in range(len(a)) if a[i]!=b[i]), None),
              "max", j+1, a[j], b[j], "totals", math.fsum(a), math.fsum(b))


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    for mode in ("default","average"):
        for case in ("first","midnight"):
            parent = work / "parent" / case / mode
            old = (pq.read_table(parent/"interchange/chanwb.parquet").to_pylist(),
                   read(parent/"sediment_budget.csv"))
            for run in ("same","revised"):
                compare(old, audit(work/run/case/mode), run)
        audit(work/"calendar"/mode)
        for name in ("daily", "src3"):
            rows = pq.read_table(work/name/mode/"interchange/chanwb.parquet").to_pylist()
            assert len(rows) == 365
            prior = 0.
            errors = []
            outputs = []
            for j, r in enumerate(rows, 1):
                assert (r["year"],r["julian"]) == (1,j)
                i,o,s,l = (r[k+" (m^3)"] for k in ("Inflow", "Outflow", "Storage", "Loss"))
                errors.append(prior+i-l-s-o)
                outputs.append(o)
                assert abs(errors[-1]) <= 144*real*(prior+i+abs(l)+s+o)+144*600*2**-149
                prior = s
            print(name,mode,"outflow m3",math.fsum(outputs),"largest residual",max(map(abs,errors)))
