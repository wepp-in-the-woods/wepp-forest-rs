"""Build a disposable copy of the shipped model plus U4 wave adapter."""

import subprocess
import sys
from pathlib import Path

from runs import HERE

# isort: split
from prepare import U3, compile_model, sub, surface
from window import shadow


def build(root):
    model = root / "model"
    model.mkdir(exist_ok=True)
    with subprocess.Popen(
        [
            "git",
            "archive",
            "f0e08a5c",
            "src",
            "Cargo.lock",
            "Cargo.toml",
            "third_party",
            "examples/p23-day94",
        ],
        cwd=HERE.parents[3],
        stdout=subprocess.PIPE,
    ) as command:
        subprocess.run(
            ["tar", "-xf", "-", "-C", model], stdin=command.stdout, check=True
        )
        assert command.wait() == 0
    src = model / "src/continuous"
    f = src / "wave.rs"
    f.write_text(shadow(f.read_text()))
    select = (U3 / "tape.rs").read_text().split("fn selected(")[1]
    f = src / "hourly.rs"
    f.write_text(
        f.read_text()
        + "\npub(super) mod live {\n"
        + surface()
        + "\nfn selected("
        + select
        + "\n"
        + (HERE / "ship.rs").read_text()
        + "\n}\n"
    )
    f = src / "driver.rs"
    t = sub(f.read_text(), "hourly::Timed::coupled(", "hourly::live::resume(")
    t = sub(
        t,
        "                    )?;\n                    timed_day = Some(day);",
        """                        (d.year as i32,julian as i32,index+1),
                    )?;
                    timed_day = Some(day);""",
    )
    key = "                let flow = flow.as_ref().unwrap();"
    t = sub(
        t,
        key,
        key
        + "\n                hourly::live::bins((d.year as i32,julian as i32,index+1),a,flow,h);",
    )
    f.write_text(t)
    compile_model(model)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
