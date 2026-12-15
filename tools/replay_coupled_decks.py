"""Audit coupled hillslope histories with optional Forest comparison."""
from convert_run import stage_control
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
    command = [ROOT/"target/release/wepp-forest-rs", "run", stage_control(manifest.parent/deck)]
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


def audit_indian_roots(folder, expected_kg_m2):
    # Indian Head day 241, OFE 1. The first layer occupies 10 of the top
    # 15 cm. A uniform spread over the entire profile fails this check.
    rows = [row for row in read_rows(folder/"carbon.csv") if row["root_c"]]
    assert [(row["ofe"], row["year"], row["julian_day"], row["layer"]) for row in rows] == [
        (1, 2017, 241, layer) for layer in range(1, 9)]
    assert all(row["buried_c"] == 0 for row in rows)
    total, shallow = expected_kg_m2
    assert math.isclose(math.fsum(row["root_c"] for row in rows), 4400 * total, abs_tol=1e-4)
    assert math.isclose(rows[0]["root_c"], 4400 * shallow * 2 / 3, abs_tol=1e-4)


def compare_carbon(folder, native):
    """Audit Forest's real32 residue balance and compare layer histories in kg C/ha."""
    previous = {}
    totals = {}
    maxima = {}
    def identity(row):
        return tuple(int(row[k]) for k in ("ofe", "layer", "year", "julian_day"))
    for a, b in zip(read_rows(native/"carbon.csv"), read_rows(folder/"carbon.csv"), strict=True):
        key = identity(a)
        assert key == identity(b) and a.keys() == b.keys(), (a, b)
        assert (a["month"], a["day"]) == (b["month"], b["day"])
        old = previous.get(key[:2])
        if old:
            assert old["closing_c"] == a["opening_c"]
        scale = max(1., a["opening_c"] + a["buried_c"] + a["root_c"], a["closing_c"])
        residual = a["opening_c"] + a["buried_c"] + a["root_c"] - a["respired_c"] - a["closing_c"]
        assert abs(residual) <= 4 * 2**-23 * scale
        assert abs(residual - a["residual_c"]) < 1e-10
        assert abs(a["processed_c"] - a["respired_c"] - a["growth_c"]) < 1e-9
        assert abs(a["closing_c"] - a["residue_c"] - a["live_c"] - a["unresolved_c"]) < 1e-9
        for field in ("live_c", "unresolved_c"):
            change = a["growth_c"] - a["turnover_c"] if field == "live_c" else a["turnover_c"]
            assert abs(a[field] - (old[field] if old else 0.) - change) < 1e-9
        for k in a:
            if not k.endswith("_c"):
                continue
            assert k == "residual_c" or a[k] >= 0
            gap = abs(a[k] - b[k])
            if k not in maxima or gap > maxima[k][-1]:
                maxima[k] = (*key, a[k], b[k], gap)
            if k == "opening_c" and old:
                continue
            if k in ("closing_c", "live_c", "unresolved_c", "residue_c"):
                totals.setdefault(k, {})[key[:2]] = (a[k], b[k])
            else:
                totals.setdefault(k, {})[key] = (a[k], b[k])
        previous[key[:2]] = a
    with (native/"carbon-comparison.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("field forest_period rust_period ofe layer year julian_day forest_day rust_day max_abs_gap".split())
        for k, values in totals.items():
            writer.writerow([k, *map(math.fsum, zip(*values.values())), *maxima[k]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--native-carbon", action="store_true", help="request the optional Forest carbon CSV")
    parser.add_argument("--calibration", type=Path, help="TOML fragment with [denitrification.coupled]")
    args = parser.parse_args()
    if args.native_carbon and not args.native:
        parser.error("--native-carbon requires --native")
    fragment, cn = "", 8.
    if args.calibration:
        import tomllib
        fragment = "\n" + args.calibration.read_text()
        cn = tomllib.loads(fragment)["denitrification"]["coupled"].get("microbial_cn",8.)

    wheat = ROOT / "docs/work-packages/20261212_coupled_calibration/wheat.toml"
    fitted = bool(fragment) and tomllib.loads(fragment) == tomllib.loads(wheat.read_text())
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
                if args.native_carbon:
                    settings["WEPP_WQ_CARBON_FILE"] = str(native/"carbon.csv")
                    disabled = work/(case+"-without-carbon")
                    shutil.copytree(folder, disabled)
                log = subprocess.check_output([args.native.resolve()], cwd=native/"runs", env=settings,
                                              input=(runs/deck).read_bytes())
                (native/"native.log").write_bytes(log)
                assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log and b"model=coupled" in log
                check(ledger,date(year,1,1),date(year+years-1,12,31),1,[1,2,3])
                if args.native_carbon:
                    plain = dict(env, WEPP_WQ_CONFIG=str(disabled/"runs"/manifest.name),
                                 WEPP_WQ_BUDGET_FILE=str(disabled/"ledger.csv"))
                    subprocess.run([args.native.resolve()], cwd=disabled/"runs", env=plain,
                                   input=(runs/deck).read_bytes(), stdout=subprocess.DEVNULL, check=True)
                    for name in ("ledger.csv", f"runs/{manifest.name}.dailyChemicals.txt"):
                        assert (native/name).read_bytes() == (disabled/name).read_bytes(), name
            settings = dict(env, WEPP_WQ_CONFIG=str(manifest), WEPP_WQ_BUDGET_FILE=str(folder/"ledger.csv"),
                            WEPP_WQ_LAYER_FILE=str(folder/"layers.csv"), WEPP_WQ_CARBON_FILE=str(folder/"carbon.csv"))
            with (folder/"daily.csv").open("wb") as out:
                subprocess.run([ROOT/"target/release/wepp-forest-rs","run",stage_control(runs/deck)],
                               cwd=runs, env=settings, check=True, stdout=out)
            if args.calibration:
                check_calibration(folder, deck, manifest, settings)
            data = audit(folder,year,years,1,3)
            balances.append(audit_carbon(folder, cn))
            if case == "indian_spray" and (not fragment or fitted):
                audit_indian_roots(folder, (0.0834164, 0.036333103) if fitted else
                                   (0.08344674, 0.036347557))
                if args.native_carbon:
                    audit_indian_roots(native, (0.0781111568, 0.0338298157) if fitted else
                                       (0.0811460391, 0.0352560617))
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
                if args.native_carbon:
                    compare_carbon(folder, native)


    with (work/"carbon-summary.csv").open("w") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow("case opening buried roots respired residue live unresolved closing max_daily_residual".split())
        writer.writerows(balances)


if __name__ == "__main__":
    main()
