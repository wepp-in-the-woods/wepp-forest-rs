"""Assemble the manual laboratory around the same pinned W06 routines."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
J = HERE.parent / "20261221_hillslope_study"
sys.path.insert(0, str(J))
from lab import build


def compile_lab(w):
    w.mkdir(exist_ok=True)
    print("Base laboratory", end=" ", flush=True)
    binary = build(w, True)
    src = w / "src/continuous"
    wave = src / "wave.rs"
    wave.write_text(
        wave.read_text().replace("fn mean_power(", "pub(super) fn mean_power(")
    )
    for name in ["couple", "pulse", "reference"]:
        shutil.copy(HERE / (name + ".rs"), src)
    with (src / "mod.rs").open("a") as f:
        for module in ["couple", "pulse", "reference"]:
            f.write(f'\ninclude!("{module}.rs");\n')
    main = w / "src/main.rs"
    main.write_text(
        main.read_text().replace("continuous::lab()", "continuous::paired_lab()")
    )
    shutil.copy(J / "inputs.csv", w)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=w, check=True
    )
    print("Coupled pulses", hashlib.sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    compile_lab(Path(sys.argv[1]).resolve())
