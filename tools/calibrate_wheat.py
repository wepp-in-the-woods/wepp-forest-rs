"""Fit one coupled reaction to the Qiu treatments and report the ±50% check."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile
import tomllib

from replay_residue_carbon import oxidation_rates
from replay_straw import write_csv
from replay_wq import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    folder = parser.parse_args().destination.resolve()
    folder.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        rates = oxidation_rates(scratch)(18, 1, 80)
        exe = scratch/"fit"
        subprocess.run(["rustc", "-O", "--edition=2024", "-Adead_code", ROOT/"tools/calibrate_wheat.rs",
                        "-o", exe], check=True)
        result = subprocess.run([exe, *map(str, rates)], text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        if result.returncode:
            raise RuntimeError(result.stderr)
        assert len(tomllib.loads(result.stderr)["denitrification"]["coupled"]) == 8
        (folder/"wheat.toml").write_text(result.stderr)
        (folder/"predictions.csv").write_text(result.stdout)

    # Prior approximate biomass readings are outside the objective.
    with (ROOT/"docs/work-packages/20261212_litter_supply/wheat.csv").open() as stream:
        live = {(r["dose"], day): float(r["observed_live"+day])
                for r in csv.DictReader(stream) if r["mode"] == "base" for day in ("14", "56")}
    with (folder/"predictions.csv").open() as source:
        rows = list(csv.DictReader(source))
    report = []
    for case in ["default", "fit"]:
        for key, ref in [("no3", "observed_no3"), ("total_c", "observed_total_c"),
                         ("atom", "observed_atom"), ("residue_c", "observed_increment_c"),
                         ("live_label", None)]:
            comparisons = []
            for r in rows:
                if r["case"] != case:
                    continue
                k = (r["dose"], r["day"])
                if ref is None and k not in live:
                    continue
                observed = float(r[ref]) if ref else live[k]
                assert observed > 0
                value = float(r[key])
                comparisons.append((abs(value/observed-1), *k, observed, value))
            count = sum(v[0] <= .5 for v in comparisons)
            peak = max(comparisons)
            report.append([case, key, count, len(comparisons), *peak])
            if case == "fit" and key in ("no3", "total_c", "atom"):
                assert count == len(comparisons) == 24
            print(case, key, count, "/", len(comparisons))
    write_csv(folder/"scores.csv",
              "case quantity within_50pct count worst_relative_error dose day observed simulated".split(), report)


if __name__ == "__main__":
    main()
