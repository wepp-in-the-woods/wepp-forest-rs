"""Summarize verified replay.py histories and native WAT controls."""
import csv
import math
import re
import sys
from pathlib import Path
from replay import cases, dates

work = Path(sys.argv[1])


def balances():
    with (work/"balances.csv").open("w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["id","balance","days","drift_m3","max_signed_m3","bound_at_max_m3","year","j","ofe"])
        for idx in ["H", "P", 1, *cases]:
            log = (work/str(idx)/"trial.log").read_text()
            checks = re.findall(r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+) at=\((\d+), (\d+), (\d+)\)",log)
            assert len(checks) == 5, idx
            for check in checks:
                out.writerow([idx, *check])


def native(idx, year, years, n):
    folder = work/str(idx)
    with next((folder/"output").glob("*.wat.dat")).open() as stream, (folder/"trial.csv").open() as trial:
        header = next(line.split() for line in stream if line.lstrip().startswith("OFE "))
        wat = (dict(zip(header, f, strict=True)) for f in map(str.split,stream) if f and f[0].isdigit())
        total = [0.,0.]
        worst = None
        for date, a, b in zip(dates(year, years, n), wat, csv.DictReader(trial), strict=True):
            assert date == tuple(int(a[k]) for k in ("OFE","Y","J"))
            assert date == (int(b["ofe"]), year+int(b["simulation_year"])-1, int(b["julian_day"]))
            if date[0] == n:
                x, y = float(a["Q"]), float(b["runoff_mm"])
                total[0] += x
                total[1] += y
                if not worst or abs(x-y)>worst[0]:
                    worst = abs(x-y),date,x,y
        print(idx, "Forest/trial terminal Q mm", worst, total)


def chemistry(idx):
    folder = work/str(idx)
    for mode in ["control","trial"]:
        preceding = {}
        pending = {}
        exported = {}
        max_mass_error = max_link = 0.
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
                max_mass_error = max(max_mass_error,abs(residual))
                if i>1:
                    for enter,leave,carry in [("surface_in","runoff","pending_dissolved_kg"),("sediment_in","sediment","pending_attached_kg"),("lateral_in","lateral_out","")]:
                        key = i,k,enter
                        closing = float(r.get(carry,0))
                        gap = preceding[k,leave]+pending.get(key,0.)-mass(enter)-closing
                        pending[key] = closing
                        max_link = max(max_link,abs(gap))
                for term in ["runoff","sediment","lateral_out"]:
                    preceding[k,term] = mass(term)
                    if int(r["outlet"]):
                        exported[k,term] = exported.get((k,term),0.)+mass(term)
        print(idx, mode, "max residual/link kg", max_mass_error, max_link, "terminal kg", exported)


if __name__ == "__main__":
    for idx in [1617,1660]:
        chemistry(idx)
    if len(sys.argv) == 2:
        balances()
        for row in [("H",1987,34,19),("P",2000,16,3),(1637,1,100,12),(1143,2020,6,5)]:
            native(*row)
