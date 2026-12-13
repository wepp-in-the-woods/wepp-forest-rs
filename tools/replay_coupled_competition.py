"""Test coupled straw in the host reaction and isolate competing ammonium sinks."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
import subprocess
import tempfile

from replay_straw import KEY, SCALE, FOREST, INPUT, run_core, write_csv, observations, pinned, replace_once


def check_native(forest, folder, library, cases):
    # Reuse the archived mineralization driver. The new layer step also
    # needs bulk density, saturation and persistent microbial inventory.
    source = pinned(forest, "straw-core.f90").decode()
    for old, new in [
        ("    use parm", "    use parm\n    use forest_wq_coupled, only: useCoupled, microbialN"),
        ("    iofe=1", "    useCoupled=.true.\n    allocate(microbialN(1,1),source=0._real64)\n    iofe=1"),
        ("    soilWater=soilWaterFC*wet", "    dryBulkDensity=1.25\n    soilWaterST=soilWaterFC\n    soilWater=soilWaterFC*wet"),
        ("i3,7(", "i3,8("),
        ("denitrification(1,1),removed", "denitrification(1,1),removed,microbialN(1,1)"),
    ]:
        source = replace_once(source, old, new)
    fields = "nitrate fresh active stable ammonium denit removed microbial".split()
    peaks = {}
    with tempfile.TemporaryDirectory() as temp:
        driver, exe = Path(temp)/"core.f90", Path(temp)/"core"
        driver.write_text(source)
        subprocess.run(["/usr/bin/gfortran", "-I", library, driver, library/"libweppwq.a", "-o", exe], check=True)
        assert len(cases) == 24
        for key, days in cases:
            opening, sample, treatment = key[-3:]
            mass = {"nitrate":0, "low":1, "medium":2.5, "high":5}[treatment]
            fraction = 15/283 if sample == "true" else 0
            text = subprocess.check_output([exe], input=f"{SCALE} {opening} {mass} {fraction}\n", text=True)
            native = [list(map(float,line.split())) for line in text.splitlines()]
            for day, row in zip(days, native[1:], strict=True):
                assert row[0] == int(day["day"])
                for field, value in zip(fields, row[1:], strict=True):
                    rust = float(day[field])
                    gap = abs(rust-value)
                    assert gap < 1.e-4, (field, key, row[0], rust, value)
                    if field not in peaks or gap > peaks[field][-1]:
                        peaks[field] = [field,opening,sample,treatment,row[0],value,rust,gap]
    write_csv(folder/"native-peaks.csv",
              "field opening_mg_kg sampled treatment day forest rust max_abs_kg_ha".split(),peaks.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--native-lib", type=Path)
    args = parser.parse_args()
    folder = args.destination.resolve()
    folder.mkdir(parents=True)
    def archive(name):
        raw = subprocess.check_output(["git","-C",args.forest,"show", FOREST+":"+INPUT.rsplit("/",1)[0]+"/ammonium/"+name+".csv"])
        return list(csv.reader(raw.decode().splitlines()))[1:]
    carneiro = archive("carneiro")
    clays = archive("paired-clays")
    inputs = []
    for depth in (30, 100):
        for start in (1, 3):
            inputs.append([20, depth, *carneiro[0][start:start+2]])
        for _, _, opening, *_ in clays:
            inputs.append([(75-32)*5/9, depth, opening, 0])
    ammonium = folder/"inputs.txt"
    ammonium.write_text("".join(" ".join(map(str, r))+"\n" for r in inputs))
    with tempfile.TemporaryDirectory() as temp:
        run_core(Path(temp), folder/"daily.csv", COUPLED_OUT=folder/"extra.csv",
                 AMMONIUM_INPUT=ammonium, AMMONIUM_OUT=folder/"oxidation.csv")
    with (folder/"oxidation.csv").open() as f:
        reader = csv.reader(f)
        def trajectory():
            return [list(map(float, next(reader))) for _ in range(23)]
        results = []
        for depth in (30, 100):
            control, amended = trajectory(), trajectory()
            for day, ca, cn, aa, an in carneiro:
                delta = [x-y for x,y in zip(amended[int(day)],control[int(day)])]
                results.append(["Carneiro","difference",depth,day,float(aa)-float(ca),
                                delta[0],float(an)-float(cn),delta[1],delta[2]])
            for soil, dose, _, observed, _ in clays:
                nh4, no3, gas = trajectory()[7]
                results.append([soil,dose,depth,7,observed,nh4,"",no3,gas])
        assert next(reader,None) is None
    write_csv(folder/"ammonium.csv",
              "soil treatment thickness_mm day observed_nh4 nh4 observed_no3 no3 nh3_loss".split(),results)
    observed = observations(args.forest)
    rows, cases = [], []
    with (folder/"daily.csv").open() as baseline, (folder/"extra.csv").open() as extra:
        reader = csv.DictReader(extra,fieldnames=next(csv.reader(baseline))+["microbial"])
        for key, group in groupby(reader, lambda r: tuple(r[k] for k in KEY)):
            days = list(group)
            assert len(days) == 30
            if key[0] == "fixed":
                cases.append((key,days))
            rows.append([*key,*observed[key[-1]],sum(float(d["denit"]) for d in days[:13]),
                         sum(float(d["denit"]) for d in days[13:]),float(days[-1]["nitrate"])/SCALE,
                         sum(float(d["volatile"]) for d in days)])
    if args.native_lib:
        check_native(args.forest, folder, args.native_lib.resolve(), cases)
    assert len(rows) == 72
    write_csv(folder/"competition.csv", [*KEY, *"observed_early observed_late observed_no3 early late no3 nh3_loss".split()],rows)


if __name__ == "__main__":
    main()
