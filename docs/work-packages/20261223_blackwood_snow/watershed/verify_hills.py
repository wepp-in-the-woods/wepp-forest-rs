"""Audit the four fitted decks, passes and water histories using the S14 checks."""

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FIT = HERE.parent / "calibration"
BASIN = HERE.parent / "basin"
sys.path[:0] = [str(FIT), str(BASIN)]
from hills import aggregate
from partition import main as partition
from run import MODES, configure


def selection():
    with (FIT / "optima.csv").open() as f:
        return {r["rule"]: float(r["value_c"]) for r in csv.DictReader(f)}


def match(rule, value, control, case):
    names = {p.name for p in control.iterdir()}
    assert len(names) == 3015 and names == {p.name for p in case.iterdir()}
    digest = hashlib.sha256()
    for name in sorted(names):
        expected = (control / name).read_bytes()
        if name.endswith(".run.toml") or name == "width.toml":
            expected = configure(expected, rule, value)
        actual = (case / name).read_bytes()
        assert actual == expected, name
        digest.update(name.encode() + b"\0" + hashlib.sha256(actual).digest())
    return digest.hexdigest()


def extract(archive, root, rule, mode, workers):
    from functools import partial

    work = root / rule
    expected = partial(match, rule, selection()[rule])
    aggregate(work, archive, mode, workers, expected)
    checks = pd.read_csv(work / "analysis" / f"{mode}-checks.csv", index_col="hill")
    ref = pd.read_csv(FIT / "balances.csv", index_col="hill")
    model = rule[0] + mode
    pair = ref[ref.model == model]
    assert len(pair) == 4
    assert checks.loc[pair.index, "hbp_sha256"].equals(pair.pass_sha256)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("step", choices=["partition", *MODES])
    p.add_argument("--workers", type=int, default=6)
    args = p.parse_args()
    if args.step == "partition":
        partition(args.archive, args.root / "HP", args.workers, args.root / "RST")
    else:
        for rule in selection():
            extract(args.archive, args.root, rule, args.step, args.workers)
