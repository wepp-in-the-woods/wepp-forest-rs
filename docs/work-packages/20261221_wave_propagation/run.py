"""Build a scratch executable from three unmodified W06 modules and a probe."""

import csv
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "20261221_boundary_experiment"
PIN = "716195208cb3180badb45b9b36b46099d9d30dee"


def read_plane():
    with (BASE / "anchor.csv").open() as f:
        (row,) = [r for r in csv.DictReader(f) if r["day"] == "1328"]
    return {k: float(v) for k, v in row.items()}


def build(work):
    folder = work / "model"
    folder.mkdir()
    for path in [
        "src/infiltration.rs",
        "src/event/ponding.rs",
        "src/continuous/wave.rs",
    ]:
        target = folder / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(subprocess.check_output(["git", "show", f"{PIN}:{path}"]))
    # The probe is a child of wave so it can initialize the private cells.
    with (folder / "src/continuous/wave.rs").open("a") as f:
        f.write('\ninclude!("probe.rs");\n')
    (folder / "src/continuous/probe.rs").write_bytes((HERE / "probe.rs").read_bytes())
    (folder / "src/main.rs").write_text("""#![allow(dead_code)]
mod infiltration;
mod event { pub mod ponding; }
mod continuous { pub mod wave; }
fn main(){ continuous::wave::experiment(); }
""")
    (folder / "Cargo.toml").write_text("""[package]
name = "propagation"
version = "0.1.0"
edition = "2024"
[workspace]
""")
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=folder, check=True)
    subprocess.run(
        [
            "cargo",
            "build",
            "--release",
            "--locked",
            "--offline",
            "--target-dir",
            folder / "target",
        ],
        cwd=folder,
        check=True,
    )
    binary = folder / "target/release/propagation"
    print("sha256", hashlib.sha256(binary.read_bytes()).hexdigest())
    a = read_plane()
    with (work / "wet.csv").open("x") as f:
        subprocess.run(
            [
                binary,
                *[
                    str(a[k])
                    for k in ("length_m", "area_m2", "alpha", "volume_m3", "slot_s")
                ],
            ],
            cwd=work,
            stdout=f,
            check=True,
        )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
