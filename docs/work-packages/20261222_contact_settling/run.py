"""Build the extra scratch module and replay one prescribed control."""

import hashlib
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
J = HERE.parent / "20261221_hillslope_study"
sys.path.insert(0, str(J))
from lab import build, read


def compile_lab(w):
    w.mkdir(exist_ok=True)
    print("Base lab SHA-256", end=" ", flush=True)
    build(w, True)
    src = w / "src"
    shutil.copy(HERE / "contact.rs", src / "continuous")
    with (src / "continuous/mod.rs").open("a") as f:
        f.write('\ninclude!("contact.rs");\n')
    main = src / "main.rs"
    main.write_text(
        main.read_text().replace("continuous::lab()", "continuous::contacts()")
    )
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=w, check=True
    )
    print(
        "Contact SHA-256",
        hashlib.sha256((w / "target/release/waves").read_bytes()).hexdigest(),
    )


def check(dest, idx, route):
    def key(r):
        return r["n"], r["loaded"]

    base = {
        (*key(r), r["class_or_6_total"]): r
        for r in read(J / "classes.csv")
        if r["id"] == idx and r["mode"] == route
    }
    largest = 0
    for r in read(dest / "minerals.csv"):
        if (
            r["method"] == "parent"
            and r["origin"] == "0"
            and r["c"] == "0.375"
            and int(r["n"]) <= 160
        ):
            old = base.pop((*key(r), r["class"]))
            for before, after in zip(
                ["in_kg", "detached_kg", "deposited_kg", "out_kg", "mobile_kg"],
                ["input_kg", "det_kg", "dep_kg", "export_kg", "mobile_kg"],
                strict=True,
            ):
                x, y = float(old[before]), float(r[after])
                diff = abs(x - y) / math.ulp(max(x, y))
                largest = max(largest, diff)
                assert x == y, (old, r, before, diff)
    assert not base
    print(idx, route, "max baseline difference (ulps)", largest, flush=True)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "build":
        compile_lab(w)
    else:
        idx, route = sys.argv[2:]
        dest = w / (idx + route)
        dest.mkdir(exist_ok=True)
        shutil.copy(J / "inputs.csv", dest)
        subprocess.run([w / "target/release/waves", idx, route], cwd=dest, check=True)
        if route in ("exact", "muscl"):
            check(dest, idx, route)
