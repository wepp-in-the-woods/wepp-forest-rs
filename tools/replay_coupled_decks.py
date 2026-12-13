"""Audit coupled hillslope histories with optional Forest comparison."""
import argparse
import csv
from datetime import date
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from replay_wq import ROOT, stage, audit, compare, read_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--native", type=Path)
    args = parser.parse_args()
    work = args.destination.resolve()
    stage(work, args.forest)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    sys.path.insert(0, str(args.forest.resolve()/"tools"))
    with (work/"comparison.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("deck species field forest_period rust_period ofe year julian_day forest_day rust_day max_abs_gap".split())
        for case, stem, year, years in [("no_wet_rich_decay","p1",2005,3),
                                        ("indian_spray","p2",2017,1)]:
            folder = work/case
            runs = folder/"runs"
            manifest = runs/(stem+".wq")
            text, count = re.subn(r'model = "(stock|soiln)"','model = "coupled"',manifest.read_text())
            assert count == 1
            manifest.write_text(text)
            deck = stem+".run"
            if args.native:
                from check_wepp_wq_budget import check
                native = work/(case+"-native")
                shutil.copytree(folder, native)
                ledger = native/"ledger.csv"
                settings = dict(env, WEPP_WQ_CONFIG=str(native/"runs"/manifest.name),
                                WEPP_WQ_BUDGET_FILE=str(ledger))
                log = subprocess.check_output([args.native.resolve()], cwd=native/"runs", env=settings,
                                              input=(runs/deck).read_bytes())
                (native/"native.log").write_bytes(log)
                assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log and b"model=coupled" in log
                check(ledger,date(year,1,1),date(year+years-1,12,31),1,[1,2,3])
            settings = dict(env, WEPP_WQ_CONFIG=str(manifest), WEPP_WQ_BUDGET_FILE=str(folder/"ledger.csv"),
                            WEPP_WQ_LAYER_FILE=str(folder/"layers.csv"))
            with (folder/"daily.csv").open("wb") as out:
                subprocess.run([ROOT/"target/release/wepp-forest-rs","run",deck],
                               cwd=runs, env=settings, check=True, stdout=out)
            data = audit(folder,year,years,1,3)
            peak = 0.
            for layer in read_rows(folder/"layers.csv"):
                assert 0 <= layer["microbial_n"] <= layer["active_organic"]
                if layer["species"] != 1:
                    assert layer["microbial_n"] == 0
                peak = max(peak,layer["microbial_n"])
            print("peak live per layer",peak)
            for field in ["immobilized","denitrification","volatilization","nitrified"]:
                print(field,sum(r[field] for k,r in data.items() if k[3] == 1))
            if case == "no_wet_rich_decay":
                assert peak > 0
            assert sum(r["applied"] for k,r in data.items() if k[3] == 3) > 0
            if args.native:
                compare(writer,case,data,ledger)


if __name__ == "__main__":
    main()
