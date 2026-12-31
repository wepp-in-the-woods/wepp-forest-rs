"""Exercise the exact compiled scheduler with prescribed initial conditions."""

import shutil
import subprocess
import sys
from pathlib import Path

from prepare import HERE, compile_model, sub


def test(w):
    check = w / "fixture"
    model = check / "model"
    shutil.copytree(
        w / "model", model, ignore=shutil.ignore_patterns("target"), dirs_exist_ok=True
    )
    src = model / "src/continuous"
    p = src / "coupled_soil.rs"
    p.write_text(
        sub(
            p.read_text(),
            "#[derive(Clone)]\npub struct Layer",
            "#[derive(Default,Clone)]\npub struct Layer",
        )
        + "\n"
        + (HERE / "fixture_soil.rs").read_text()
    )
    p = src / "scheduled.rs"
    p.write_text(p.read_text() + "\n" + (HERE / "fixture.rs").read_text())
    p = src / "mod.rs"
    p.write_text(p.read_text() + "\npub fn fixture(){distributed::driver::cases()}\n")
    (src.parent / "main.rs").write_text(
        "fn main(){wepp_forest_rs::continuous::fixture()}\n"
    )
    compile_model(model)
    (check / "trial").write_text("room\n")
    for name in ["cases", "repeat"]:
        with (check / (name + ".csv")).open("wb") as f:
            subprocess.run(
                [model / "target/release/wepp-forest-rs"],
                cwd=check,
                stdout=f,
                check=True,
            )
    assert (check / "cases.csv").read_bytes() == (check / "repeat.csv").read_bytes()


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve())
