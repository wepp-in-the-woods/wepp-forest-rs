"""Build a temporary fixed-C:N hillslope experiment with the trial litter module."""
import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys

from replay_wq import ROOT, read_rows
from replay_straw import write_csv


def replace(path, edits):
    text = path.read_text()
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path.write_text(text)


def build(folder):
    for name in ["Cargo.toml", "Cargo.lock"]:
        shutil.copy(ROOT/name, folder)
    for name in ["src", "third_party", "tools", "examples"]:
        shutil.copytree(ROOT/name, folder/name, ignore=shutil.ignore_patterns("__pycache__"))
    wq = folder/"src/continuous/wq"
    shutil.copy(ROOT/"tools/litter.rs", wq)
    replace(wq/"mod.rs", [
        ("mod carbon;", "mod carbon;\nmod litter;"),
        ("struct State {", "struct State {\n    litter: Vec<litter::Litter>,"),
        ("self.sites.push(State {", "self.sites.push(State {\n            litter: vec![litter::Litter::default(); layers.len()],"),
    ])
    # Retain the host 80/20 N release and fixed C:N. Both are needed
    # for the unmodified production ledger to apply in this experiment.
    replace(wq/"reaction.rs", [
        ("let x = coupled::LayerDay {", "let day_input = coupled::LayerDay {"),
        ("}\n                    .configured(params);", """};
                    let mode = std::env::var("LITTER_TEST").unwrap();
                    let x = if mode == "base" {
                        day_input.configured(params)
                    } else {
                        let trial = litter::Trial {
                            split: mode.contains("split"), limit: mode.contains("limit"),
                            net: false, flexible: false, lignin: 0.12,
                        };
                        self.litter[j].step(&day_input, &trial).transfer
                    };"""),
    ])
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=folder, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    work = args.destination.resolve()
    work.mkdir(parents=True)
    build(work)
    summary, differences = [], []
    for mode in ["base", "limit", "split", "split_limit"]:
        out = work/mode
        subprocess.run([sys.executable, work/"tools/replay_coupled_decks.py", args.forest.resolve(), out],
                       check=True, env=dict(os.environ, LITTER_TEST=mode))
        with (out/"carbon-summary.csv").open() as f:
            reader = csv.reader(f)
            header = next(reader)
            for row in reader:
                summary.append([mode, *row])
                if mode == "base":
                    continue
                case = row[0]
                def series(arm):
                    return {(r["ofe"], r["year"], r["julian_day"]): r
                            for r in read_rows(work/arm/case/"ledger.csv") if r["species"] == 1}
                a, b = series("base"), series(mode)
                assert a.keys() == b.keys()
                for field in ("immobilized", "denitrification", "volatilization", "uptake", "bottom", "runoff"):
                    key = max(a, key=lambda k: abs(a[k][field]-b[k][field]))
                    differences.append([mode, case, field, sum(r[field] for r in a.values()),
                                        sum(r[field] for r in b.values()), *key, a[key][field], b[key][field],
                                        abs(a[key][field]-b[key][field])])
    write_csv(work/"stocks.csv", ["mode", *header], summary)
    write_csv(work/"differences.csv",
              "mode case field base_total trial_total ofe year day base trial max_abs".split(), differences)


if __name__ == "__main__":
    main()
