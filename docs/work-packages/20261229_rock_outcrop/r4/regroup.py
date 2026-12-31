"""Share identical management records across OFEs and compare full outputs, holding physical geometry fixed."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from stage import deck, put, sha


def shared(source, path):
    lines = source.read_text().splitlines()
    n = int(lines[1].split()[0])
    assert n > 1

    def pos(mark):
        return next(i for i, s in enumerate(lines) if mark in s)

    # Cedar's repeated crop, initial and annual records differ only in names
    # and crop references. Validate the complete bodies before aliasing.
    for mark, width, ref in [
        ("# ncrop", 12, None),
        ("# nini", 13, 6),
        ("# nscen", 19, 5),
    ]:
        start = pos(mark) + 1
        for j in range(n):
            block = lines[start + j * width : start + (j + 1) * width]
            if ref is not None:
                assert int(block[ref].split()[0]) == j + 1
                block[ref] = "shared crop"
            if j == 0:
                first = block[1:]
            else:
                assert block[1:] == first, (source, mark, j)
    ini = pos("Initial Condition Scenario indices") + 1
    assert list(map(int, lines[ini : ini + n])) == list(range(1, n + 1))
    lines[ini : ini + n] = ["1"] * n
    k = 0
    for i, line in enumerate(lines):
        if "# yearly index" in line:
            assert int(line.split()[0]) == 1 + k % n
            lines[i] = "1 # shared annual scenario"
            k += 1
    assert k == n * 24
    path.write_text("\n".join(lines) + "\n")


def run(x):
    solver = x / "fresh/target/release/wepp-forest-rs"

    def test(pair):
        a, h = pair
        src = x / "inputs" / deck(a)
        ref = x / a / str(h)
        d = x / "regroup" / a / str(h)
        d.mkdir(parents=True)
        for name in (
            "frost.txt",
            "pmetpara.txt",
            f"p{h}.run.toml",
            f"p{h}.cli",
            f"p{h}.sol",
            f"p{h}.slp",
        ):
            (d / name).symlink_to(src / name)
        man = f"p{h}.man"
        shared(src / man, d / man)
        shutil.copyfile(ref / "fractions", d / "fractions")
        with (d / "pass.hbp").open("xb") as out, (d / "log").open("x") as log:
            subprocess.run(
                [solver, "write-pass", d / f"p{h}.run.toml"],
                cwd=d,
                stdout=out,
                stderr=log,
                check=True,
            )
        fields = {"water": "water", "terminal": "terminal", "pass": "pass.hbp"}
        row = {
            "arm": a,
            "hill": h,
            "original_sha": sha(src / man),
            "shared_sha": sha(d / man),
            "solver_sha": sha(solver),
        }
        for name, f in fields.items():
            row[name + "_sha"] = sha(d / f)
        return row

    with ThreadPoolExecutor(3) as pool:
        rows = list(
            pool.map(test, [(a, h) for h in [790, 149, 793] for a in ["A", "D0", "D1"]])
        )
    put(pd.DataFrame(rows), x / "regroup.csv")


def confirm(x):
    df = pd.read_csv(x / "regroup.csv")
    assert len(df) == 9
    for r in df.itertuples():
        base = x / r.arm / str(r.hill)
        assert (base / "ok").exists()
        for f, digest in [
            ("water", r.water_sha),
            ("terminal", r.terminal_sha),
            ("pass.hbp", r.pass_sha),
        ]:
            assert sha(base / f) == digest, (r.arm, r.hill, f)
    put(df, x / "results/regroup.csv")


if __name__ == "__main__":
    x = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "run":
        run(x)
    else:
        confirm(x)
