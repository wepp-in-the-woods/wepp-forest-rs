"""D7a1 manual, full-history hillslope and channel replays on copies of D25."""

import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
D7 = HERE.parent / "d7a"
sys.path.insert(0, str(D7))
from cases import case_path, digest
from run import command

GRID = ("0.05", "0.1", "0.2", "0.4", "1", "3.6")


def subset(hills, n):
    if n == len(hills):
        return hills
    mid = (np.arange(n) + 0.5) * hills.area.sum() / n
    ids = hills.area.cumsum().searchsorted(mid)
    assert len(set(ids)) == n
    return hills.iloc[ids]


def replacements(k):
    if k not in {"source", "sealed"}:
        return lambda _: k
    soils = pd.read_csv(HERE / "soils.csv")
    # Every archived footer class maps to one source value in this basin.
    soils["value"] = (
        soils.source_mm_h.fillna(soils.footer_mm_h)
        if k == "source"
        else np.where(soils.footer_mm_h == 0, 0, 0.115)
    )
    classes = soils[["footer_mm_h", "value"]].drop_duplicates()
    assert classes.footer_mm_h.is_unique
    values = classes.set_index("footer_mm_h").value.to_dict()
    return lambda old: str(values[float(old)])


def prepare(src, home, k, bf):
    replace = replacements(k)
    target = home / "runs"
    target.mkdir(parents=True, exist_ok=True)
    (home / "output").mkdir(exist_ok=True)
    count = 0
    for p in src.iterdir():
        dst = target / p.name
        if re.fullmatch(r"p\d+\.sol", p.name) and k != "control":
            data, n = re.subn(
                r"^1 10000\.0 ([\d.]+)$",
                lambda match: "1 10000.0 " + replace(match[1]),
                p.read_text(),
                flags=re.MULTILINE,
            )
            count += n
        elif p.name == "gwcoeff.txt":
            data = p.read_text().replace("0.04\t", bf + "\t")
            assert float(data.splitlines()[1].split()[0]) == float(bf)
        else:
            if not dst.exists():
                dst.symlink_to(p)
            assert dst.samefile(p)
            continue
        if not dst.exists():
            dst.write_text(data)
        assert not dst.is_symlink() and dst.read_text() == data
    assert count == (0 if k == "control" else 2335)


def simulate(args):
    case, i = args
    target = case / f"output/H{i}.hbp"
    out = case / f"hills/{i}"
    if target.exists():
        assert target.samefile(out / target.name)
        return 0
    rc = command(
        case,
        str(i),
        [model, "hillslopes", out, case / f"runs/p{i}.run.toml", "--threads", "1"],
    )
    if not rc:
        os.link(out / target.name, target)
    print(case.name, i, rc, flush=True)
    return rc


if __name__ == "__main__":
    src, scratch = [Path(p).resolve() for p in sys.argv[1:3]]
    d25 = case_path(src, "D25")
    hashes = json.loads((D7 / "inputs.json").read_text())
    assert digest(d25 / "runs") == hashes["inputs"]["D25"]
    hills = pd.read_csv(d25 / "audit.csv").set_index("hill").sort_index()
    n, workers = map(int, sys.argv[3:5])
    bf = sys.argv[5]
    model = src / "d6"
    assert hashlib.sha256(model.read_bytes()).hexdigest() == hashes["binaries"]["d6"]
    chosen = subset(hills, n).sort_values("cpu_s", ascending=False)
    cases = []
    for k in sys.argv[6:] or GRID:
        home = scratch / f"k{k}-b{bf}"
        prepare(d25 / "runs", home, k, bf)
        cases.append(home)
    tasks = [(home, i) for i in chosen.index for home in cases]
    with ThreadPoolExecutor(workers) as pool:
        codes = list(pool.map(simulate, tasks))
    assert not any(codes)
