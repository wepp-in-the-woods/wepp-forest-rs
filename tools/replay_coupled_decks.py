"""Audit coupled hillslope histories with optional Forest comparison."""
import argparse
import csv
from datetime import date
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from replay_wq import ROOT, stage, audit, compare, read_rows


def audit_carbon(folder, microbial_cn=8.):
    prior = {}
    totals = {}
    opening = 0.
    peak = 0.
    n = (r for r in read_rows(folder/"layers.csv") if r["species"] == 1)
    for row, layer in zip(read_rows(folder/"carbon.csv"), n, strict=True):
        assert all(row[k] == layer[k] for k in ("year","month","day","julian_day","ofe","layer"))
        idx = row["ofe"],row["layer"]
        old = prior.get(idx)
        if old:
            assert old["closing_c"] == row["opening_c"]
        else:
            opening += row["opening_c"]
        def previous(k):
            return old[k] if old else 0.
        for k,v in row.items():
            if k.endswith("_c") and k != "residual_c":
                assert v >= 0
                totals[k] = totals.get(k,0.) + v
        checks = [
            row["live_c"] - microbial_cn*layer["microbial_n"],
            row["live_c"] - previous("live_c") - row["growth_c"] + row["turnover_c"],
            row["unresolved_c"] - previous("unresolved_c") - row["turnover_c"],
            row["processed_c"] - row["growth_c"] - row["respired_c"],
            row["closing_c"] - row["residue_c"] - row["live_c"] - row["unresolved_c"],
            math.fsum([row["opening_c"],row["buried_c"],row["root_c"],-row["respired_c"],-row["closing_c"]]),
        ]
        assert max(map(abs,checks)) < 1e-9, (row,checks)
        peak = max(peak,abs(checks[-1]))
        prior[idx] = row
    assert totals["growth_c"] > 0 and totals["turnover_c"] > 0
    stocks = [math.fsum(r[k] for r in prior.values())
              for k in ("residue_c","live_c","unresolved_c","closing_c")]
    assert abs(opening+totals["buried_c"]+totals["root_c"]-totals["respired_c"]-stocks[-1]) < 1e-9
    return [folder.name, opening, totals["buried_c"], totals["root_c"], totals["respired_c"], *stocks, peak]


def check_calibration(folder, deck, manifest, settings):
    # The optional writer must never change chemical transfers.
    output = folder/"without-carbon"
    output.mkdir()
    env = dict(settings, WEPP_WQ_BUDGET_FILE=str(output/"ledger.csv"),
               WEPP_WQ_LAYER_FILE=str(output/"layers.csv"))
    del env["WEPP_WQ_CARBON_FILE"]
    command = [ROOT/"target/release/wepp-forest-rs", "run", deck]
    with (output/"daily.csv").open("wb") as stream:
        subprocess.run(command, cwd=manifest.parent, env=env, stdout=stream, check=True)
    for file in ("daily.csv", "ledger.csv", "layers.csv"):
        assert (folder/file).read_bytes() == (output/file).read_bytes()
    original = manifest.read_text()
    invalid = manifest.with_name("invalid.wq")
    for model in ("stock", "soiln"):
        invalid.write_text(original.replace('model = "coupled"', f'model = "{model}"'))
        bad = {k: v for k, v in settings.items() if not k.startswith("WEPP_WQ_")}
        result = subprocess.run(command, cwd=manifest.parent, capture_output=True,
                                env=dict(bad, WEPP_WQ_CONFIG=str(invalid)))
        assert result.returncode and b"[denitrification.coupled] requires" in result.stderr, result.stderr
    invalid.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--calibration", type=Path, help="TOML fragment with [denitrification.coupled]")
    args = parser.parse_args()
    fragment, cn = "", 8.
    if args.calibration:
        import tomllib
        if args.native:
            parser.error("The Forest comparator has no coupled calibration keys")
        fragment = "\n" + args.calibration.read_text()
        cn = tomllib.loads(fragment)["denitrification"]["coupled"].get("microbial_cn",8.)

    work = args.destination.resolve()
    stage(work, args.forest)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    sys.path.insert(0, str(args.forest.resolve()/"tools"))
    balances = []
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
            manifest.write_text(text+fragment)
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
                            WEPP_WQ_LAYER_FILE=str(folder/"layers.csv"), WEPP_WQ_CARBON_FILE=str(folder/"carbon.csv"))
            with (folder/"daily.csv").open("wb") as out:
                subprocess.run([ROOT/"target/release/wepp-forest-rs","run",deck],
                               cwd=runs, env=settings, check=True, stdout=out)
            if args.calibration:
                check_calibration(folder, deck, manifest, settings)
            data = audit(folder,year,years,1,3)
            balances.append(audit_carbon(folder, cn))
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


    with (work/"carbon-summary.csv").open("w") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow("case opening buried roots respired residue live unresolved closing max_daily_residual".split())
        writer.writerows(balances)


if __name__ == "__main__":
    main()
