"""Assemble the manual laboratory around the same pinned W06 routines."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
K = HERE.parent / "20261222_contact_settling"
J = HERE.parent / "20261221_hillslope_study"
sys.path.insert(0, str(J))
from lab import build


def compile_lab(w):
    w.mkdir(exist_ok=True)
    print("Base laboratory", end=" ", flush=True)
    binary = build(w, True)
    src = w / "src/continuous"
    body = (K / "contact.rs").read_text()
    # Share the reaction and clock, without any prior routing loop.
    (src / "reaction.rs").write_text(body.split("struct Frame {")[0])
    for name in ["track", "experiment", "cycle"]:
        shutil.copy(HERE / (name + ".rs"), src)
    with (src / "mod.rs").open("a") as f:
        for module in ["reaction", "track", "experiment", "cycle"]:
            f.write(f'\ninclude!("{module}.rs");\n')
    main = w / "src/main.rs"
    main.write_text(
        main.read_text().replace("continuous::lab()", "continuous::front_lab()")
    )
    shutil.copy(J / "inputs.csv", w)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=w, check=True
    )
    print("Moving front", hashlib.sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    compile_lab(Path(sys.argv[1]).resolve())
