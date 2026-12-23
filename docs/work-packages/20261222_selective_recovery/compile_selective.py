"""Compile the diagnostic in a new pinned W06 laboratory, outside production."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "20261222_finite_release"
sys.path.insert(0, str(PREVIOUS))
from build_release import build, replace


def compile_experiment(lab):
    build(lab)
    src = lab / "src/continuous"
    shutil.copy(HERE / "selective.rs", src)
    with (src / "mod.rs").open("a") as f:
        f.write('\ninclude!("selective.rs");\n')
    main = lab / "src/main.rs"
    main.write_text(
        replace(
            main.read_text(), "continuous::paired_lab()", "continuous::selective_lab()"
        )
    )
    subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release"], cwd=lab, check=True
    )


if __name__ == "__main__":
    compile_experiment(Path(sys.argv[1]).resolve())
