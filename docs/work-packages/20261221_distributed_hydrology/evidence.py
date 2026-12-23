"""Summarize verified replay.py histories and native WAT controls."""
import csv
import math
import re
import sys
from itertools import islice
from pathlib import Path
from replay import cases, dates, inventory

work = Path(sys.argv[1])
# Complete days only, fixed at the requested stop. Never infer completion
# or a zero residual from a truncated file.
limits = {"H": 7298 * 19, 1536: 3365 * 19} if "--prefix" in sys.argv else {}


def prefixes():
    with (work/"prefixes.csv").open("w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["id","rows","through_year","through_j","quantity","max_ofe","year","j",
                      "control","trial","terminal_control_sum","terminal_trial_sum"])
        for idx, limit in limits.items():
            folder = work/str(idx)
            start, years = (1987,34) if idx == "H" else (2008,17)
            worst, totals = {}, {}
            with (folder/"control.csv").open() as a, (folder/"trial.csv").open() as b:
                data = zip(dates(start, years, 19),csv.DictReader(a),csv.DictReader(b), strict=True)
                for count,(date,x,y) in enumerate(islice(data,limit),1):
                    for r in (x,y):
                        assert date == (int(r["ofe"]), start+int(r["simulation_year"])-1, int(r["julian_day"]))
                    for k in ("runoff_mm","qofe_mm","surface_runon_mm","peak_mm_h","sed_leave_kg_m"):
                        left, right = float(x[k]), float(y[k])
                        assert math.isfinite(left+right) and min(left,right) >= 0.
                        gap = abs(left-right)
                        if k not in worst or gap > worst[k][0]:
                            worst[k] = (gap,*date,x[k],y[k])
                        if date[0] == 19:
                            t = totals.setdefault(k,[0.,0.])
                            t[0] += left
                            t[1] += right
            assert count == limit and date[0] == 19
            for k in worst:
                out.writerow([idx,count,*date[1:],k,*worst[k][1:],*totals[k]])


def balances():
    with (work/"balances.csv").open("w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["id","balance","days","drift_m3","max_signed_m3","bound_at_max_m3","year","j","ofe"])
        for idx in ["H", "P", 1, *cases]:
            if idx in limits:
                continue
            log = (work/str(idx)/"trial.log").read_text()
            assert "distributed=upwind strips=32" in log
            checks = re.findall(r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+) at=\((\d+), (\d+), (\d+)\)", log)
            assert [x[0] for x in checks] == ["surface", "soil", "link", "lateral", "hill"], idx
            n = {"H": 19, "P": 3}.get(idx) or int(inventory[idx-1]["ofes"])
            for check in checks:
                assert int(check[1])*n == counts[str(idx)], idx
                assert math.isfinite(float(check[2])) and abs(float(check[3])) <= float(check[4])
                out.writerow([idx, *check])


# Compare the selected dates and the previous day's entering stocks.
# The native water balance has no sediment or peak column.
events = {
    "H": [(19,1987,44), (19,1995,48), (19,1996,37)],
    "P": [(2,2014,290), (3,2012,75)],
    1637: [(12,86,44)],
    1143: [(5,2025,352)],
}


def native(idx, year, years, n, out):
    folder = work/str(idx)
    with (next((folder/"output").glob("*.wat.dat")).open() as stream,
          (folder/"control.csv").open() as base,
          (folder/"trial.csv").open() as trial):
        header = next(line.split() for line in stream if line.lstrip().startswith("OFE "))
        wat = (dict(zip(header, f, strict=True)) for f in map(str.split,stream) if f and f[0].isdigit())
        total = [0.,0.,0.]
        worst = None
        series = zip(dates(year, years, n), wat, csv.DictReader(base), csv.DictReader(trial), strict=True)
        for date, a, b, c in islice(series,limits.get(idx)):
            assert date == tuple(int(a[k]) for k in ("OFE","Y","J"))
            for r in (b,c):
                assert date == (int(r["ofe"]), year+int(r["simulation_year"])-1, int(r["julian_day"]))
            if date in events[idx] or (*date[:2],date[2]+1) in events[idx]:
                out.writerow([idx,*date,"Forest",*(a[k] for k in (
                    "P","RM","Snow-Water","SoilWaterTotal","UpStrmQ","SubRIn","QOFE","Q")),"",""])
                for label,r in [("control",b),("trial",c)]:
                    out.writerow([idx,*date,label,*(r[k] for k in (
                        "precipitation_mm","liquid_input_mm","snow_water_mm","soil_water_total_mm",
                        "surface_runon_mm","subsurface_runon_mm","qofe_mm","runoff_mm",
                        "peak_mm_h","sed_leave_kg_m"))])
            if date[0] == n:
                flows = float(a["Q"]), float(b["runoff_mm"]), float(c["runoff_mm"])
                for i,x in enumerate(flows):
                    total[i] += x
                gap = abs(flows[0]-flows[2])
                if not worst or gap > worst[0]:
                    worst = gap,date,*flows
        print(idx, "Forest/control/trial terminal Q mm", worst, total)


def chemistry(idx, out):
    folder = work/str(idx)
    for mode in ["control","trial"]:
        preceding = {}
        pending = {}
        exported = {}
        opening, closing, external = {}, {}, {}
        max_mass_error, max_link = {}, {}
        with (folder/(mode+".wq.csv")).open() as stream:
            for r in csv.DictReader(stream):
                i, k = int(r["ofe"]), int(r["species"])
                a = float(r["area_ha"])
                def mass(key):
                    return float(r.get(key,0))*a
                # Reconstruct daily kg using stocks and external fluxes.
                sources = "opening applied wet dry fixation residue_added surface_in sediment_in lateral_in"
                sinks = "closing residue_removed runoff sediment lateral_out tile bottom denitrification volatilization decay harvest grazed"
                residual = math.fsum([mass(s) for s in sources.split()]+[-mass(s) for s in sinks.split()])
                assert math.isfinite(residual)
                max_mass_error[k] = max(max_mass_error.get(k,0.),abs(residual))
                opening.setdefault((i,k), mass("opening"))
                closing[i,k] = mass("closing")
                inflow = "applied wet dry fixation residue_added"
                loss = "residue_removed tile bottom denitrification volatilization decay harvest grazed"
                external.setdefault(k,[]).extend(mass(t) for t in inflow.split())
                external[k].extend(-mass(t) for t in loss.split())
                if i>1:
                    for enter,leave,carry in [("surface_in","runoff","pending_dissolved_kg"),("sediment_in","sediment","pending_attached_kg"),("lateral_in","lateral_out","")]:
                        key = i,k,enter
                        queued = float(r.get(carry,0))
                        gap = preceding[k,leave]+pending.get(key,0.)-mass(enter)-queued
                        pending[key] = queued
                        assert math.isfinite(gap)
                        max_link[k] = max(max_link.get(k,0.),abs(gap))
                for term in ["runoff","sediment","lateral_out"]:
                    preceding[k,term] = mass(term)
                    if int(r["outlet"]):
                        exported.setdefault((k,term),[]).append(mass(term))
        for k in sorted(external):
            start = math.fsum(v for (_,s),v in opening.items() if s == k)
            end = math.fsum(v for (_,s),v in closing.items() if s == k)
            transit = math.fsum(v for (_,s,_),v in pending.items() if s == k)
            exits = [math.fsum(exported[k,t]) for t in ("runoff","sediment","lateral_out")]
            residual = math.fsum([start, *external[k], -end, -transit, *(-x for x in exits)])
            out.writerow([idx,mode,k,start,math.fsum(external[k]),*exits,end,transit,
                          residual,max_mass_error[k],max_link[k]])


if __name__ == "__main__":
    with (work/"chemistry.csv").open("w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["id","model","species","opening_kg","net_external_supply_kg",
                      "dissolved_kg","attached_kg","lateral_kg","closing_kg","pending_kg",
                      "residual_kg","max_abs_local_kg","max_abs_link_kg"])
        for idx in [1617,1660]:
            chemistry(idx, out)
    if len(sys.argv) == 2 or limits:
        if limits:
            prefixes()
        with (work/"pairs.csv").open() as pairs:
            counts = {r["id"]:int(r["rows"]) for r in csv.DictReader(pairs)}
        balances()
        with (work/"events.csv").open("w") as stream:
            out = csv.writer(stream, lineterminator="\n")
            out.writerow(["id","ofe","year","j","model","precipitation_mm","liquid_input_mm",
                          "snow_water_mm","soil_water_total_mm","surface_runon_mm","subsurface_runon_mm",
                          "qofe_mm","runoff_mm","peak_mm_h","sed_leave_kg_m"])
            for row in [("H",1987,34,19),("P",2000,16,3),(1637,1,100,12),(1143,2020,6,5)]:
                native(*row, out)
